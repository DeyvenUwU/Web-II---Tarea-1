from django import forms
from .models import Folder


class FolderForm(forms.ModelForm):
    class Meta:
        model = Folder
        fields = ['name', 'parent']
        widgets = {'parent': forms.HiddenInput()}


class FileUploadForm(forms.Form):
    folder = forms.ModelChoiceField(queryset=Folder.objects.all(), required=False)
