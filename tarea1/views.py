from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.http import HttpResponse
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.db import transaction
from django.contrib import messages
import os
import uuid

from .models import Folder, File
from .forms import FolderForm, FileUploadForm


def index(request):
    folders = Folder.objects.filter(parent__isnull=True)
    files = File.objects.filter(folder__isnull=True)
    all_folders = Folder.objects.all()
    return render(request, 'tarea1/list.html', {'folders': folders, 'files': files, 'all_folders': all_folders})


def detallesFolder(request, folder_id):
    folder = get_object_or_404(Folder, id=folder_id)
    folders = folder.subfolders.all()
    files = folder.files.all()
    create_form = FolderForm(initial={'parent': folder})
    upload_form = FileUploadForm(initial={'folder': folder})
    all_folders = Folder.objects.all()
    return render(request, 'tarea1/folder.html', {
        'folder': folder, 'folders': folders, 'files': files,
        'create_form': create_form, 'upload_form': upload_form,
        'all_folders': all_folders, 'current_folder_id': folder_id,
    })


def detallesArchivo(request, file_id):
    f = get_object_or_404(File, id=file_id)
    all_folders = Folder.objects.all()
    is_pdf = f.is_pdf
    current_folder_id = f.folder.id if f.folder else None
    return render(request, 'tarea1/file.html', {'file': f, 'all_folders': all_folders, 'is_pdf': is_pdf, 'current_folder_id': current_folder_id})


def crearFolder(request):
    if request.method == 'POST':
        form = FolderForm(request.POST)
        if form.is_valid():
            parent = form.cleaned_data.get('parent')
            name = form.cleaned_data.get('name').strip()
            
            if parent:
                existing = Folder.objects.filter(parent=parent, name=name).exists()
                redirect_id = parent.id
            else:
                existing = Folder.objects.filter(parent__isnull=True, name=name).exists()
                redirect_id = None
            
            if existing:
                messages.error(request, f'Ya existe una carpeta con el nombre "{name}" en esta ubicación.')
                if redirect_id:
                    return redirect('tarea1:folder_detail', folder_id=redirect_id)
                return redirect('tarea1:index')
            
            folder = form.save()
            if folder.parent:
                return redirect('tarea1:folder_detail', folder_id=folder.parent.id)
            return redirect('tarea1:index')
    return redirect('tarea1:index')


def subirArchivos(request):
    if request.method == 'POST':
        form = FileUploadForm(request.POST, request.FILES)
        if form.is_valid():
            folder = form.cleaned_data.get('folder')
            files = request.FILES.getlist('files')
            created = []
            skipped = []
            allowed = ('pdf', 'jpg', 'jpeg', 'png', 'gif', 'bmp', 'svg', 'webp', 'tif', 'tiff')
            for f in files:
                name = f.name.lower()
                ext = name.split('.')[-1]
                if ext not in allowed:
                    # skip disallowed files
                    skipped.append((f.name, 'Extensión no permitida'))
                    continue
                
                # check if file with same name already exists in this folder
                existing = File.objects.filter(folder=folder, file__endswith=f.name).exists()
                if existing:
                    skipped.append((f.name, 'Ya existe un archivo con este nombre'))
                    continue
                
                obj = File.objects.create(folder=folder, file=f)
                created.append(obj)
            
            if skipped:
                skip_msg = '; '.join([f"{name} ({reason})" for name, reason in skipped])
                messages.warning(request, f'Algunos archivos no se subieron: {skip_msg}')
            
            if created:
                messages.success(request, f'{len(created)} archivo(s) subido(s) exitosamente.')
            
            if folder:
                return redirect('tarea1:folder_detail', folder_id=folder.id)
            return redirect('tarea1:index')
    return redirect('tarea1:index')


def gatherDescendantFolders(folder):
    result = [folder]
    for sub in folder.subfolders.all():
        result.extend(gatherDescendantFolders(sub))
    return result


def copyFileToFolder(src_filefield, dest_folder):
    # read source file from storage and save a copy under dest folder
    try:
        with default_storage.open(src_filefield.name, 'rb') as fh:
            data = fh.read()
    except Exception:
        return None
    filename = os.path.basename(src_filefield.name)
    new_name = f"uploads/folder_{dest_folder.id}/{uuid.uuid4().hex}_{filename}"
    saved_name = default_storage.save(new_name, ContentFile(data))
    new_file = File.objects.create(folder=dest_folder, file=saved_name)
    return new_file


def borrarFolder(request, folder_id):
    if request.method != 'POST':
        return redirect('tarea1:folder_detail', folder_id=folder_id)
    folder = get_object_or_404(Folder, id=folder_id)
    # delete files from storage
    descendants = gatherDescendantFolders(folder)
    for f in descendants:
        for fileobj in f.files.all():
            try:
                fileobj.file.delete(save=False)
            except Exception:
                pass

    folder.delete()
    return redirect('tarea1:index')


def renombrarFolder(request, folder_id):
    if request.method != 'POST':
        return redirect('tarea1:folder_detail', folder_id=folder_id)
    folder = get_object_or_404(Folder, id=folder_id)
    parent_id = folder.parent.id if folder.parent else None
    new_name = request.POST.get('name')
    if new_name:
        new_name = new_name.strip()
        existing = Folder.objects.filter(parent=folder.parent, name=new_name).exclude(id=folder.id).exists()
        if existing:
            messages.error(request, f'Ya existe una carpeta con el nombre "{new_name}" en esta ubicación.')
        else:
            folder.name = new_name
            folder.save()
            messages.success(request, f'Carpeta renombrada a "{new_name}".')
    
    if parent_id:
        return redirect('tarea1:folder_detail', folder_id=parent_id)
    return redirect('tarea1:index')


def isDescendant(potential_parent, folder):
    if potential_parent is None:
        return False
    current = potential_parent
    while current is not None:
        if current.id == folder.id:
            return True
        current = current.parent
    return False


def moverFolder(request, folder_id):
    if request.method != 'POST':
        return redirect('tarea1:folder_detail', folder_id=folder_id)
    folder = get_object_or_404(Folder, id=folder_id)
    dest_id = request.POST.get('parent')
    dest = None
    if dest_id:
        try:
            dest = Folder.objects.get(id=int(dest_id))
        except Exception:
            dest = None
    if dest and (dest.id == folder.id or isDescendant(dest, folder)):
        return redirect('tarea1:folder_detail', folder_id=folder.id)
    folder.parent = dest
    folder.save()
    if dest:
        return redirect('tarea1:folder_detail', folder_id=dest.id)
    return redirect('tarea1:index')


def copiarFolder(request, folder_id):
    if request.method != 'POST':
        return redirect('tarea1:folder_detail', folder_id=folder_id)
    src = get_object_or_404(Folder, id=folder_id)
    dest_id = request.POST.get('parent')
    dest = None
    if dest_id:
        try:
            dest = Folder.objects.get(id=int(dest_id))
        except Exception:
            dest = None

    @transaction.atomic
    def copyRecursive(s_folder, parent_dest):
        new_folder = Folder.objects.create(name=s_folder.name, parent=parent_dest)
        for fileobj in s_folder.files.all():
            copyFileToFolder(fileobj.file, new_folder)
        for sub in s_folder.subfolders.all():
            copyRecursive(sub, new_folder)
        return new_folder

    new_root = copyRecursive(src, dest)
    if dest:
        return redirect('tarea1:folder_detail', folder_id=dest.id)
    return redirect('tarea1:index')


def borrarArchivo(request, file_id):
    if request.method != 'POST':
        return redirect('tarea1:index')
    f = get_object_or_404(File, id=file_id)
    parent = f.folder
    try:
        f.file.delete(save=False)
    except Exception:
        pass
    f.delete()
    if parent:
        return redirect('tarea1:folder_detail', folder_id=parent.id)
    return redirect('tarea1:index')


def renombrarArchivo(request, file_id):
    if request.method != 'POST':
        return redirect('tarea1:file_detail', file_id=file_id)
    f = get_object_or_404(File, id=file_id)
    parent_folder_id = f.folder.id if f.folder else None
    new_name = request.POST.get('name')
    if not new_name:
        if parent_folder_id:
            return redirect('tarea1:folder_detail', folder_id=parent_folder_id)
        return redirect('tarea1:index')
    
    orig_ext = os.path.splitext(f.file.name)[1]
    if '.' not in new_name:
        new_name = new_name + orig_ext
    
    existing = File.objects.filter(folder=f.folder, file__endswith=new_name).exclude(id=f.id).exists()
    if existing:
        messages.error(request, f'Ya existe un archivo con el nombre "{new_name}" en esta ubicación.')
        if parent_folder_id:
            return redirect('tarea1:folder_detail', folder_id=parent_folder_id)
        return redirect('tarea1:index')
    
    dest_folder = f.folder
    folder_part = f"folder_{dest_folder.id}" if dest_folder else "root"
    new_path = f"uploads/{folder_part}/{new_name}"
    try:
        with default_storage.open(f.file.name, 'rb') as fh:
            data = fh.read()
        saved = default_storage.save(new_path, ContentFile(data))
        f.file.delete(save=False)
        f.file.name = saved
        f.save()
        messages.success(request, f'Archivo renombrado a "{new_name}".')
    except Exception as e:
        messages.error(request, f'Error al renombrar: {str(e)}')
    
    if parent_folder_id:
        return redirect('tarea1:folder_detail', folder_id=parent_folder_id)
    return redirect('tarea1:index')


def moverArchivo(request, file_id):
    if request.method != 'POST':
        return redirect('tarea1:file_detail', file_id=file_id)
    f = get_object_or_404(File, id=file_id)
    dest_id = request.POST.get('parent')
    dest = None
    if dest_id:
        try:
            dest = Folder.objects.get(id=int(dest_id))
        except Exception:
            dest = None
    f.folder = dest
    f.save()
    if dest:
        return redirect('tarea1:folder_detail', folder_id=dest.id)
    return redirect('tarea1:index')


def copiarArchivo(request, file_id):
    if request.method != 'POST':
        return redirect('tarea1:file_detail', file_id=file_id)
    f = get_object_or_404(File, id=file_id)
    dest_id = request.POST.get('parent')
    dest = None
    if dest_id:
        try:
            dest = Folder.objects.get(id=int(dest_id))
        except Exception:
            dest = None
    if dest is None:
        try:
            with default_storage.open(f.file.name, 'rb') as fh:
                data = fh.read()
            filename = os.path.basename(f.file.name)
            new_name = f"uploads/root/{uuid.uuid4().hex}_{filename}"
            saved = default_storage.save(new_name, ContentFile(data))
            File.objects.create(folder=None, file=saved)
        except Exception:
            pass
        return redirect('tarea1:index')
    else:
        copyFileToFolder(f.file, dest)
        return redirect('tarea1:folder_detail', folder_id=dest.id)
