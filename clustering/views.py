from django.shortcuts import render, redirect
from .models import UploadedFile, TrajectoryCluster
from .services import run_clustering_pipeline




def upload_file(request):
    if request.method == 'POST':
        # This handles the file upload
        uploaded_file = request.FILES['file']
        
        # Create a new UploadedFile object in the database
        new_file = UploadedFile(file=uploaded_file, status='UPLOADED')
        new_file.save()
        run_clustering_pipeline(new_file.id)
        return redirect('upload-success', file_id=new_file.id)
    
    # If it's not a POST request, just show the blank upload form
    return render(request, 'clustering/upload.html')




def upload_success(request, file_id):
    # This is a simple page to confirm the upload worked.
    # We can get the file object using its ID
    file_obj = UploadedFile.objects.get(id=file_id)
    return render(request, 'clustering/upload_success.html', {'file_obj': file_obj})





def show_results(request, file_id):
    # Get the file and its related cluster data
    file_obj = UploadedFile.objects.get(id=file_id)
    clusters = TrajectoryCluster.objects.filter(uploaded_file=file_obj).order_by('cluster_label')

    context = {
        'file_obj': file_obj,
        'clusters': clusters,
    }
    return render(request, 'clustering/results.html', context)