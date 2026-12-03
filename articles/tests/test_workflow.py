from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from articles.models import Article, ArticleEvent, Category

class WorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.author = User.objects.create_user('writer', password='StrongTestPass!42')
        cls.other = User.objects.create_user('other', password='StrongTestPass!42')
        cls.editor = User.objects.create_user('editor', password='StrongTestPass!42')
        cls.reader = User.objects.create_user('reader', password='StrongTestPass!42')
        cls.admin = User.objects.create_superuser('admin', password='StrongTestPass!42')
        for user in (cls.author, cls.other):
            user.groups.add(Group.objects.get(name='Author'))
        cls.editor.groups.add(Group.objects.get(name='Editor'))
        cls.category = Category.objects.create(name='Engineering', slug='engineering')
        cls.draft = Article.objects.create(title='Private draft', slug='private-draft', summary='Secret summary', body='Private body', category=cls.category, author=cls.author)
        cls.published = Article.objects.create(title='Public article', slug='public-article', summary='Public summary', body='<script>alert(1)</script> searchable', category=cls.category, author=cls.author, status='published', published_at=timezone.now())

    def payload(self, title='New article'):
        return {'title': title, 'summary': 'Example summary', 'body': 'Example content', 'category': self.category.pk}

    def test_public_only_sees_published(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, 'Public article')
        self.assertNotContains(response, 'Private draft')
        self.assertEqual(self.client.get(self.draft.get_absolute_url()).status_code, 404)
        response = self.client.get(self.published.get_absolute_url())
        self.assertContains(response, '&lt;script&gt;')
        self.assertNotContains(response, '<script>alert(1)</script>')

    def test_search_category_and_pagination(self):
        for index in range(7):
            Article.objects.create(title=f'Example {index}', slug=f'example-{index}', summary='Test', body='Searchable', category=self.category, author=self.author, status='published', published_at=timezone.now())
        response = self.client.get(reverse('home'), {'q': 'searchable', 'category': 'engineering', 'page': 2})
        self.assertEqual(response.context['page_obj'].paginator.count, 8)
        self.assertEqual(len(response.context['page_obj']), 2)
        self.assertContains(response, 'q=searchable')
        self.assertEqual(self.client.get(reverse('home'), {'q': 'Secret'}).context['page_obj'].paginator.count, 0)

    def test_anonymous_and_reader_cannot_create(self):
        url = reverse('article_create')
        self.assertEqual(self.client.post(url, self.payload()).status_code, 302)
        self.client.force_login(self.reader)
        self.assertEqual(self.client.post(url, self.payload()).status_code, 403)

    def test_author_creates_draft_ignoring_forged_status_and_author(self):
        self.client.force_login(self.author)
        response = self.client.post(reverse('article_create'), {**self.payload(), 'status': 'published', 'author': self.other.pk})
        self.assertEqual(response.status_code, 302)
        article = Article.objects.get(title='New article')
        self.assertEqual(article.status, 'draft')
        self.assertEqual(article.author, self.author)
        self.assertTrue(article.events.filter(action='created').exists())
        self.client.post(reverse('article_create'), self.payload())
        self.assertEqual(Article.objects.filter(title='New article').count(), 2)

    def test_author_can_edit_own_draft_only(self):
        self.client.force_login(self.author)
        self.assertEqual(self.client.post(reverse('article_edit', args=[self.draft.pk]), self.payload('Updated')).status_code, 302)
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.title, 'Updated')
        self.assertEqual(self.client.post(reverse('article_edit', args=[self.published.pk]), self.payload()).status_code, 403)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse('article_preview', args=[self.draft.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse('article_edit', args=[self.draft.pk]), self.payload()).status_code, 403)
        self.assertNotContains(self.client.get(reverse('dashboard')), 'Updated')

    def test_author_cannot_publish_or_manage_categories(self):
        self.client.force_login(self.author)
        self.assertEqual(self.client.post(reverse('article_transition', args=[self.draft.pk, 'publish'])).status_code, 403)
        self.assertEqual(self.client.get(reverse('categories')).status_code, 403)
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.status, 'draft')

    def test_editor_lifecycle_and_audit(self):
        self.client.force_login(self.editor)
        self.assertContains(self.client.get(reverse('dashboard')), 'Private draft')
        for action, status in [('publish', 'published'), ('archive', 'archived'), ('restore', 'draft')]:
            url = reverse('article_transition', args=[self.draft.pk, action])
            self.assertEqual(self.client.get(url).status_code, 405)
            self.assertEqual(self.client.post(url).status_code, 302)
            self.draft.refresh_from_db()
            self.assertEqual(self.draft.status, status)
            self.assertEqual(self.client.get(self.draft.get_absolute_url()).status_code, 200 if status == 'published' else 404)
        self.assertIsNone(self.draft.published_at)
        self.assertEqual(ArticleEvent.objects.filter(article=self.draft).count(), 3)
        self.client.post(reverse('article_transition', args=[self.draft.pk, 'archive']))
        self.assertEqual(ArticleEvent.objects.filter(article=self.draft).count(), 3)

    def test_category_management_and_protection(self):
        self.client.force_login(self.editor)
        self.assertEqual(self.client.post(reverse('category_create'), {'name': 'Product', 'description': 'Product news'}).status_code, 302)
        category = Category.objects.get(name='Product')
        self.client.post(reverse('category_edit', args=[category.pk]), {'name': 'Design', 'description': ''})
        category.refresh_from_db()
        self.assertEqual(category.name, 'Design')
        self.client.post(reverse('category_delete', args=[self.category.pk]))
        self.assertTrue(Category.objects.filter(pk=self.category.pk).exists())
        self.client.post(reverse('category_delete', args=[category.pk]))
        self.assertFalse(Category.objects.filter(pk=category.pk).exists())

    def test_validation_csrf_and_logout(self):
        self.client.force_login(self.author)
        response = self.client.post(reverse('article_create'), {**self.payload(), 'body': '   '})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors)
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.editor)
        self.assertEqual(csrf_client.post(reverse('article_transition', args=[self.draft.pk, 'publish'])).status_code, 403)
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.assertEqual(self.client.post(reverse('logout')).status_code, 302)

    def test_admin_can_manage_and_health(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('admin:index')).status_code, 200)
        self.assertEqual(self.client.get(reverse('health')).json(), {'status': 'ok'})

    def test_login_and_invalid_password(self):
        self.assertEqual(self.client.post(reverse('login'), {'username': 'writer', 'password': 'wrong'}).status_code, 200)
        self.assertRedirects(self.client.post(reverse('login'), {'username': 'writer', 'password': 'StrongTestPass!42'}), reverse('dashboard'))
