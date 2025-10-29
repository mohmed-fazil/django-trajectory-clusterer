from django.db import models

class UploadedFile(models.Model):
    file = models.FileField(upload_to='uploads/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, default='PENDING')

    def __str__(self):
        # This gives a nice name in the admin panel
        return self.file.name
    



class TrajectoryCluster(models.Model):
    # Link this result to the original file
    uploaded_file = models.ForeignKey(UploadedFile, on_delete=models.CASCADE)
    
    # These are the columns from your features_df
    trajectory_id = models.IntegerField()
    cluster_label = models.IntegerField()
    
    # Store the features you engineered
    avg_speed_kmh = models.FloatField(null=True)
    max_altitude_m = models.FloatField(null=True)
    total_altitude_change_m = models.FloatField(null=True)
    total_distance_km = models.FloatField(null=True)
    duration_sec = models.FloatField(null=True)

    def __str__(self):
        return f"Track {self.trajectory_id} -> Cluster {self.cluster_label}"    