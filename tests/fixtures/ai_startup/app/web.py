import boto3

s3 = boto3.client("s3")


def save_upload(name: str, data: bytes) -> None:
    s3.put_object(Bucket="acme-uploads", Key=name, Body=data)
