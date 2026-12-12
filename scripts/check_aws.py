"""Read-only AWS configuration check. Never print credential values."""
import json
import boto3
from app.config import settings

def main():
    config=settings(); session=boto3.Session(region_name=config.aws_region)
    creds=session.get_credentials()
    print(json.dumps({'region':config.aws_region,'model_configured':bool(config.bedrock_model_id),'credential_provider':creds.method if creds else 'none'}))
    # Deliberately no inference or resource provisioning. Model access requires a separate live check.

if __name__=='__main__':main()
