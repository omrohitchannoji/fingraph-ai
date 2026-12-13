"""Read-only AWS configuration check. Never print credential values."""
import json
import argparse
import boto3
from botocore.config import Config
from app.config import settings

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-identity', action='store_true', help='Call STS without printing account IDs, ARNs or credentials')
    args = parser.parse_args()
    config=settings(); session=boto3.Session(region_name=config.aws_region)
    creds=session.get_credentials()
    report = {'region':config.aws_region,'model_configured':bool(config.bedrock_model_id),'credential_provider':creds.method if creds else 'none', 'identity':'not_checked', 'inference_performed':False}
    if args.verify_identity:
        try:
            session.client('sts', config=Config(connect_timeout=5, read_timeout=10, retries={'total_max_attempts':1})).get_caller_identity()
            report['identity'] = 'verified'
        except Exception as exc:
            report['identity'] = 'failed'
            report['error_type'] = type(exc).__name__
            report['error_code'] = getattr(exc, 'response', {}).get('Error', {}).get('Code', 'unknown')
    print(json.dumps(report))
    # Deliberately no inference or resource provisioning. Model access requires a separate live check.

if __name__=='__main__':main()
