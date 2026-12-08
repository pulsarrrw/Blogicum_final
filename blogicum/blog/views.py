from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import PostForm, CommentForm, UserForm
from .models import Post, Category, Comment


def posts_queryset():
    return Post.objects.select_related('author', 'category', 'location').annotate(comment_count=Count('comments')).order_by('-pub_date', '-pk')


def published(qs):
    return qs.filter(is_published=True, category__is_published=True, pub_date__lte=timezone.now())


def page(request, qs):
    return Paginator(qs, 10).get_page(request.GET.get('page'))


def index(request):
    return render(request, 'blog/index.html', {'page_obj': page(request, published(posts_queryset()))})


def category_posts(request, category_slug):
    category = get_object_or_404(Category, slug=category_slug, is_published=True)
    return render(request, 'blog/category.html', {'category': category, 'page_obj': page(request, published(posts_queryset()).filter(category=category))})


def profile(request, username):
    user = get_object_or_404(get_user_model(), username=username)
    qs = posts_queryset().filter(author=user)
    if request.user != user:
        qs = published(qs)
    return render(request, 'blog/profile.html', {'profile': user, 'page_obj': page(request, qs)})


def visible_post(request, post_id):
    qs = posts_queryset()
    if request.user.is_authenticated and qs.filter(pk=post_id, author=request.user).exists():
        return get_object_or_404(qs, pk=post_id)
    return get_object_or_404(published(qs), pk=post_id)


def post_detail(request, post_id):
    post = visible_post(request, post_id)
    return render(request, 'blog/detail.html', {'post': post, 'form': CommentForm(), 'comments': post.comments.select_related('author')})


@login_required
def edit_profile(request):
    form = UserForm(request.POST if request.method == 'POST' else None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        return redirect('blog:profile', username=user.username)
    return render(request, 'blog/user.html', {'form': form})


@login_required
def create_post(request):
    form = PostForm(request.POST if request.method == 'POST' else None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post_id)
    form = PostForm(request.POST if request.method == 'POST' else None, request.FILES or None, instance=post)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/create.html', {'form': form, 'post': post})


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'post': post, 'form': PostForm(instance=post), 'delete': True})


@login_required
def add_comment(request, post_id):
    post = visible_post(request, post_id)
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.author = request.user
            comment.post = post
            comment.save()
        else:
            return render(request, 'blog/detail.html', {'post': post, 'form': form, 'comments': post.comments.select_related('author')})
    return redirect('blog:post_detail', post_id=post_id)


@login_required
def edit_comment(request, post_id, comment_id):
    visible_post(request, post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post_id=post_id)
    if comment.author != request.user:
        return redirect('blog:post_detail', post_id=post_id)
    form = CommentForm(request.POST if request.method == 'POST' else None, instance=comment)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'form': form, 'comment': comment, 'post': comment.post})


@login_required
def delete_comment(request, post_id, comment_id):
    visible_post(request, post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post_id=post_id)
    if comment.author != request.user:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment, 'post': comment.post, 'delete': True})
