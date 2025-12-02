from django.urls import path
from . import views

app_name = 'tarea1'

urlpatterns = [
    path('', views.index, name='index'),
    path('folder/<int:folder_id>/', views.detallesFolder, name='folder_detail'),
    path('file/<int:file_id>/', views.detallesArchivo, name='file_detail'),
    path('create-folder/', views.crearFolder, name='create_folder'),
    path('upload-files/', views.subirArchivos, name='upload_files'),
    
    #pa las carpetas
    path('folder/<int:folder_id>/delete/', views.borrarFolder, name='folder_delete'),
    path('folder/<int:folder_id>/rename/', views.renombrarFolder, name='folder_rename'),
    path('folder/<int:folder_id>/move/', views.moverFolder, name='folder_move'),
    path('folder/<int:folder_id>/copy/', views.copiarFolder, name='folder_copy'),
    
    #pa los archivos
    path('file/<int:file_id>/delete/', views.borrarArchivo, name='file_delete'),
    path('file/<int:file_id>/rename/', views.renombrarArchivo, name='file_rename'),
    path('file/<int:file_id>/move/', views.moverArchivo, name='file_move'),
    path('file/<int:file_id>/copy/', views.copiarArchivo, name='file_copy'),
]
