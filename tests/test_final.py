import pytest
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from blog.models import Category, Post, Comment

pytestmark = pytest.mark.django_db

@pytest.fixture
def records(django_user_model):
    owner = django_user_model.objects.create_user(username='owner')
    other = django_user_model.objects.create_user(username='other')
    category = Category.objects.create(title='Category', slug='category')
    post = Post.objects.create(title='Public', text='Text', author=owner,
                               category=category, pub_date=timezone.now())
    return owner, other, category, post


def test_visibility(client, records):
    owner, other, category, post = records
    url = reverse('blog:post_detail', args=[post.pk])
    assert client.get(url).status_code == 200
    post.pub_date = timezone.now() + timedelta(days=1)
    post.save()
    assert client.get(url).status_code == 404
    client.force_login(owner)
    assert client.get(url).status_code == 200


def test_permissions(client, records):
    owner, other, category, post = records
    client.force_login(other)
    for name in ('edit_post', 'delete_post'):
        assert client.post(reverse('blog:' + name, args=[post.pk])).status_code == 302
    assert Post.objects.filter(pk=post.pk).exists()
    client.force_login(owner)
    assert client.get(reverse('blog:delete_post', args=[post.pk])).status_code == 200
    assert Post.objects.filter(pk=post.pk).exists()
    client.post(reverse('blog:delete_post', args=[post.pk]))
    assert not Post.objects.filter(pk=post.pk).exists()


def test_comments(client, records):
    owner, other, category, post = records
    url = reverse('blog:add_comment', args=[post.pk])
    assert client.post(url, {'text': 'Hello'}).status_code == 302
    assert not Comment.objects.exists()
    client.force_login(other)
    assert client.post(url, {'text': 'Hello'}).status_code == 302
    assert Comment.objects.get().author == other


def test_pagination(client, records):
    owner, other, category, post = records
    for i in range(11):
        Post.objects.create(title=str(i), text='Text', author=owner,
                            category=category, pub_date=timezone.now())
    for name, args in [('index', []), ('profile', [owner.username]),
                       ('category_posts', [category.slug])]:
        response = client.get(reverse('blog:' + name, args=args))
        assert len(response.context['page_obj']) == 10
