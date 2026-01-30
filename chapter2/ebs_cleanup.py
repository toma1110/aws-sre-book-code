import boto3
import datetime
from botocore.exceptions import ClientError

def cleanup_snapshots(days=30, dry_run=True):
    """
    指定した日数より古いEBSスナップショットを削除する
    
    Args:
        days (int): 削除対象とする経過日数 (デフォルト: 30日)
        dry_run (bool): Trueの場合は実際の削除を行わず、対象を表示するだけ (デフォルト: True)
    """
    ec2 = boto3.client('ec2')
    sts = boto3.client('sts')
    
    # アカウントID取得（所有者のスナップショットのみを対象にするため）
    account_id = sts.get_caller_identity()["Account"]
    
    print(f"=== EBS Snapshot Cleanup (DryRun={dry_run}) ===")
    print(f"Target: Older than {days} days")
    
    # 削除基準日の計算 (タイムゾーン考慮: UTC)
    limit_date = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
    
    try:
        # 自アカウントのスナップショットを取得
        response = ec2.describe_snapshots(OwnerIds=[account_id])
        snapshots = response['Snapshots']
        
        target_count = 0
        deleted_count = 0
        
        for snap in snapshots:
            start_time = snap['StartTime']
            snap_id = snap['SnapshotId']
            
            # 作成日が基準日より古いかチェック
            if start_time < limit_date:
                target_count += 1
                volume_size = snap.get('VolumeSize', 'Unknown')
                print(f"[TARGET] ID: {snap_id}, Date: {start_time}, Size: {volume_size}GiB")
                
                if not dry_run:
                    try:
                        ec2.delete_snapshot(SnapshotId=snap_id)
                        print(f"  -> Deleted {snap_id}")
                        deleted_count += 1
                    except ClientError as e:
                        if 'InUse' in str(e):
                            print(f"  -> SKIP: Snapshot is in use (AMI etc.)")
                        else:
                            print(f"  -> ERROR: {e}")
        
        print(f"--- Summary ---")
        print(f"Found targets: {target_count}")
        if not dry_run:
            print(f"Deleted: {deleted_count}")
        else:
            print(f"Deleted: 0 (DryRun Mode)")

    except Exception as e:
        print(f"Critical Error: {e}")

if __name__ == "__main__":
    # 安全のためデフォルトはDryRun=True
    # 実行時はここを False に変えるか、引数で制御するように改造する
    cleanup_snapshots(days=30, dry_run=True)
