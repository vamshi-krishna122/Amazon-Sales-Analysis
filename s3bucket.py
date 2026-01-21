import boto3

s3 = boto3.client('s3')

bucket_name = 'test-bucket-csv1245'

s3.create_bucket(Bucket=bucket_name)

print('bucket is created')

file_name = 'result.csv'

s3.upload_file(file_name,bucket_name,file_name)

print("File is Uploaded")