import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='Category', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('name', models.CharField(max_length=80, unique=True)),
            ('slug', models.SlugField(max_length=100, unique=True)),
            ('description', models.CharField(blank=True, max_length=240)),
        ], options={'ordering': ['name'], 'verbose_name_plural': 'categories'}),
        migrations.CreateModel(name='Article', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('title', models.CharField(max_length=180)), ('slug', models.SlugField(max_length=200, unique=True)),
            ('summary', models.CharField(max_length=280)), ('body', models.TextField()),
            ('status', models.CharField(choices=[('draft','Draft'),('published','Published'),('archived','Archived')], default='draft', max_length=12)),
            ('created_at', models.DateTimeField(auto_now_add=True)), ('updated_at', models.DateTimeField(auto_now=True)),
            ('published_at', models.DateTimeField(blank=True, null=True)),
            ('author', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='articles', to=settings.AUTH_USER_MODEL)),
            ('category', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='articles', to='articles.category')),
        ], options={'ordering': ['-updated_at', '-pk'], 'indexes': [models.Index(fields=['status', '-published_at'], name='article_public_idx')],
            'constraints': [models.CheckConstraint(condition=~models.Q(status='published') | models.Q(published_at__isnull=False), name='published_requires_date')]}),
        migrations.CreateModel(name='ArticleEvent', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('action', models.CharField(max_length=32)), ('created_at', models.DateTimeField(auto_now_add=True)),
            ('actor', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ('article', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='events', to='articles.article')),
        ], options={'ordering': ['-created_at', '-pk']}),
    ]
