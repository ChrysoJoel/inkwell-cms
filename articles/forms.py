from django import forms

from .models import Article, Category


class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = ["title", "summary", "category", "body"]
        widgets = {
            "body": forms.Textarea(
                attrs={"rows": 14, "placeholder": "Write your article in plain text…"}
            ),
            "summary": forms.Textarea(
                attrs={"rows": 3, "placeholder": "A short introduction…"}
            ),
        }

    def clean_body(self):
        body = self.cleaned_data["body"].strip()
        if not body:
            raise forms.ValidationError("Article content is required.")
        return body


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "description"]
