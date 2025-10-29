import pandas as pd
import numpy as np
from math import radians, cos, sin, asin, sqrt

from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

# Import our new Django models
from .models import UploadedFile, TrajectoryCluster

def haversine(lon1, lat1, lon2, lat2):
    """
    Calculate the great circle distance in kilometers between two points 
    on the earth (specified in decimal degrees)
    """
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a)) 
    r = 6371 # Radius of earth in kilometers.
    return c * r


def run_clustering_pipeline(file_id):
    """
    This is the main function that runs our entire clustering process.
    """
    try:
        # 1. Get the file object from the database
        file_obj = UploadedFile.objects.get(id=file_id)
        
        # We need the *full file path* to give to pandas
        # file_obj.file.path gives us this
        file_path = file_obj.file.path
        
        # 2. --- Load and Process Data (from notebook) ---
        df = pd.read_csv(file_path)
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
        df = df.sort_values(by=['trajectory_id', 'timestamp'])

        # 3. --- Feature Engineering (from notebook) ---
        df['time_diff_sec'] = df.groupby('trajectory_id')['timestamp'].diff().dt.total_seconds()
        df['prev_lat'] = df.groupby('trajectory_id')['latitude'].shift(1)
        df['prev_lon'] = df.groupby('trajectory_id')['longitude'].shift(1)
        df.fillna(0, inplace=True)

        df['distance_km'] = df.apply(
            lambda row: haversine(row['prev_lon'], row['prev_lat'], row['longitude'], row['latitude']) 
            if row['time_diff_sec'] > 0 else 0, 
            axis=1
        )
        
        df['speed_kmh'] = (df['distance_km'] / ((df['time_diff_sec'] / 3600.0) + 1e-6))
        df.replace([np.inf, -np.inf, np.nan], 0, inplace=True)
        df['alt_change_m'] = df.groupby('trajectory_id')['altitude'].diff().fillna(0)

        # 4. --- Aggregate Features (from notebook) ---
        features_df = df.groupby('trajectory_id').agg(
            avg_speed_kmh=('speed_kmh', 'mean'),
            max_altitude_m=('altitude', 'max'),
            total_altitude_change_m=('alt_change_m', 'sum'),
            total_distance_km=('distance_km', 'sum'),
            duration_sec=('time_diff_sec', 'sum')
        )
        features_df.fillna(0, inplace=True)

        # 5. --- Clustering (from notebook) ---
        feature_columns = features_df.columns
        scaler = StandardScaler()
        features_scaled = scaler.fit_transform(features_df[feature_columns])
        
        # We use n_init=10 to avoid a warning
        kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
        clusters_kmeans = kmeans.fit_predict(features_scaled)
        features_df['cluster_label'] = clusters_kmeans

        # 6. --- Save Results to Database ---
        # Clear old results for this file, if any
        TrajectoryCluster.objects.filter(uploaded_file=file_obj).delete()

        # Iterate over the features_df and save each row to our model
        for trajectory_id, row in features_df.iterrows():
            TrajectoryCluster.objects.create(
                uploaded_file=file_obj,
                trajectory_id=int(trajectory_id),
                cluster_label=int(row['cluster_label']),
                avg_speed_kmh=row['avg_speed_kmh'],
                max_altitude_m=row['max_altitude_m'],
                total_altitude_change_m=row['total_altitude_change_m'],
                total_distance_km=row['total_distance_km'],
                duration_sec=row['duration_sec']
            )

        # 7. Mark the file as 'COMPLETED'
        file_obj.status = 'COMPLETED'
        file_obj.save()

    except Exception as e:
        # If anything fails, mark it as 'FAILED'
        print(f"Error processing file {file_id}: {e}")
        try:
            file_obj = UploadedFile.objects.get(id=file_id)
            file_obj.status = 'FAILED'
            file_obj.save()
        except UploadedFile.DoesNotExist:
            print("File object not found.")