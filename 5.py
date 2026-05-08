from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class PublishedManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(status='published')

    def get_popular_posts(self):
        posts = self.get_queryset()
        popular = []

        for post in posts:
            if post.views > 1000:
                post.comment_count = post.comments.count()
                popular.append(post)

        popular.sort(key=lambda x: x.views, reverse=True)
        return popular[:10]

    def get_recent(self, days=7):
        since = timezone.now() - timezone.timedelta(days=days)
        return self.get_queryset().filter(created_at__gte=since)

    def search(self, term):
        return self.get_queryset().filter(
            models.Q(title__contains=term) | models.Q(content__contains=term)
        )


class Post(models.Model):
    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('published', 'Published'),
        ('archived', 'Archived'),
    )

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200)
    content = models.TextField()
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    status = models.CharField(max_length=20, default='draft')
    views = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    published = PublishedManager()
    objects = models.Manager()

    class Meta:
        ordering = ['-created_at']

    def increment_views(self):
        self.views += 1
        self.save()


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


def get_blog_stats():
    posts = Post.published.all()

    total_views = 0
    total_comments = 0
    for post in posts.prefetch_related('comments'):
        total_views += post.views
        total_comments += post.comments.count()

    authors = set()
    for post in posts:
        authors.add(post.author.username)

    return {
        'total_posts': len(posts),
        'total_views': total_views,
        'total_comments': total_comments,
        'authors': list(authors),
    }