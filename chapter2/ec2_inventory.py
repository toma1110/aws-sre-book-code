import boto3
import csv
import datetime

def get_all_regions():
    """利用可能な全リージョン名を取得する"""
    ec2_client = boto3.client('ec2', region_name='us-east-1')
    regions = [region['RegionName'] for region in ec2_client.describe_regions()['Regions']]
    return regions

def get_instances_in_region(region_name):
    """指定されたリージョンのEC2インスタンス情報を取得する"""
    ec2 = boto3.resource('ec2', region_name=region_name)
    instances_data = []
    
    # 実行中と停止中のインスタンスのみ対象
    filters = [
        {'Name': 'instance-state-name', 'Values': ['running', 'stopped']}
    ]

    try:
        # インスタンス一覧取得
        instances = ec2.instances.filter(Filters=filters)
        
        for instance in instances:
            # Nameタグの取得
            name_tag = ''
            if instance.tags:
                for tag in instance.tags:
                    if tag['Key'] == 'Name':
                        name_tag = tag['Value']
                        break
            
            instances_data.append({
                'Region': region_name,
                'InstanceId': instance.id,
                'Name': name_tag,
                'Type': instance.instance_type,
                'State': instance.state['Name'],
                'LaunchTime': instance.launch_time.isoformat(),
                'PrivateIP': instance.private_ip_address
            })
            
    except Exception as e:
        print(f"Error in {region_name}: {e}")
        
    return instances_data

def generate_inventory_report(filename='ec2_inventory.csv'):
    """全リージョンの棚卸しを行いCSVに出力する"""
    print("Fetching region list...")
    regions = get_all_regions()
    all_instances = []
    
    print(f"Found {len(regions)} regions. Starting scan...")
    
    for i, region in enumerate(regions, 1):
        print(f"[{i}/{len(regions)}] Scanning {region}...")
        instances = get_instances_in_region(region)
        all_instances.extend(instances)
        
    # CSV出力
    if all_instances:
        fieldnames = ['Region', 'InstanceId', 'Name', 'Type', 'State', 'LaunchTime', 'PrivateIP']
        
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(all_instances)
            
        print(f"\nDone! Report saved to {filename}")
        print(f"Total instances found: {len(all_instances)}")
    else:
        print("\nNo instances found.")

if __name__ == "__main__":
    generate_inventory_report()
