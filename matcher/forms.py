from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .data.job_roles import JOB_ROLES

ALLOWED_EXT = ('.pdf', '.docx')
MAX_MB = 5


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(label='Name', max_length=60, required=True)

    class Meta:
        model = User
        fields = ('first_name', 'username', 'email', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        if commit:
            user.save()
        return user


class AnalyzeForm(forms.Form):
    category = forms.ChoiceField(choices=[(c, c) for c in JOB_ROLES])
    role = forms.CharField()
    resume = forms.FileField()
    job_description = forms.CharField(required=False, widget=forms.Textarea)

    def clean_resume(self):
        f = self.cleaned_data['resume']
        if not f.name.lower().endswith(ALLOWED_EXT):
            raise forms.ValidationError('Please upload a PDF or DOCX file.')
        if f.size > MAX_MB * 1024 * 1024:
            raise forms.ValidationError(f'File is larger than {MAX_MB} MB.')
        return f

    def clean(self):
        data = super().clean()
        cat, role = data.get('category'), data.get('role')
        if cat and role and role not in JOB_ROLES.get(cat, {}):
            self.add_error('role', 'Choose a role from the selected category.')
        return data


class FeedbackForm(forms.Form):
    rating = forms.IntegerField(min_value=1, max_value=5)
    usability_score = forms.IntegerField(min_value=1, max_value=5)
    feature_satisfaction = forms.IntegerField(min_value=1, max_value=5)
    missing_features = forms.CharField(required=False, widget=forms.Textarea)
    improvement_suggestions = forms.CharField(required=False, widget=forms.Textarea)
    user_experience = forms.CharField(required=False, widget=forms.Textarea)
