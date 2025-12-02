from django.db import models
from django.core.validators import FileExtensionValidator


class Folder(models.Model):
    name = models.CharField(max_length=255)
    parent = models.ForeignKey(
        'self', null=True, blank=True, related_name='subfolders', on_delete=models.CASCADE
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


def uploadToFolder(instance, filename):
    folder_part = f"folder_{instance.folder.id}" if instance.folder else "root"
    return f"uploads/{folder_part}/{filename}"


class File(models.Model):
    folder = models.ForeignKey(Folder, null=True, blank=True, related_name='files', on_delete=models.CASCADE)
    file = models.FileField(
        upload_to=uploadToFolder,
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'jpg', 'jpeg', 'png', 'gif', 'bmp', 'svg', 'webp', 'tif', 'tiff'])]
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return self.file.name.split('/')[-1]

    @property
    def name(self):
        return self.__str__()

    @property
    def is_pdf(self):
        return self.file.name.lower().endswith('.pdf')