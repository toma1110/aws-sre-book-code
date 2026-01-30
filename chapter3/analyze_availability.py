import boto3
import datetime
import sys

# 設定：対象のALB名などを指定（実際には自分の環境に合わせて変更してください）
# ALB名は 'app/my-load-balancer/50dc6c495c0c9188' のような形式
ALB_NAME = 'app/my-target-alb/xxxxxx'
SLO_TARGET = 99.9  # 目標稼働率 (%)

def get_metric_sum(cloudwatch, metric_name, start_time, end_time):
    """
    指定された期間のメトリクスの合計値を取得する
    """
    response = cloudwatch.get_metric_statistics(
        Namespace='AWS/ApplicationELB',
        MetricName=metric_name,
        Dimensions=[
            {
                'Name': 'LoadBalancer',
                'Value': ALB_NAME
            },
        ],
        StartTime=start_time,
        EndTime=end_time,
        Period=86400 * 14,  # 期間全体を1つのデータポイントとして取得しようとする（最大幅に注意）
        Statistics=['Sum']
    )
    
    datapoints = response.get('Datapoints', [])
    if not datapoints:
        return 0.0
    
    # 複数のデータポイントが返ってきた場合は合計する
    return sum(p['Sum'] for p in datapoints)

def main():
    cloudwatch = boto3.client('cloudwatch', region_name='ap-northeast-1')
    
    # 過去2週間（14日間）を対象とする
    end_time = datetime.datetime.now()
    start_time = end_time - datetime.timedelta(days=14)
    
    print(f"Collecting metrics from {start_time.date()} to {end_time.date()}...")
    
    try:
        # 1. 全リクエスト数の取得
        total_requests = get_metric_sum(cloudwatch, 'RequestCount', start_time, end_time)
        
        # 2. 5xxエラー数の取得 (HTTPCode_ELB_5XX_Count はALB起因, HTTPCode_Target_5XX_Count はアプリ起因)
        # SREとしては両方見るべきだが、ここではユーザー影響を見るためELBの5XXを見る例とする
        error_count_elb = get_metric_sum(cloudwatch, 'HTTPCode_ELB_5XX_Count', start_time, end_time)
        error_count_target = get_metric_sum(cloudwatch, 'HTTPCode_Target_5XX_Count', start_time, end_time)
        total_errors = error_count_elb + error_count_target

        if total_requests == 0:
            print("No requests found in this period.")
            return

        # 3. SLI (稼働率) の計算
        # Availability = (RequestCount - 5XXCount) / RequestCount
        availability = (1.0 - (total_errors / total_requests)) * 100.0
        
        # 4. 結果の出力
        print("\n--- Availability Report ---")
        print(f"Total Requests  : {int(total_requests):,}")
        print(f"Total 5xx Errors: {int(total_errors):,}")
        print("---------------------------")
        print(f"Current Availability: {availability:.4f}%")
        print(f"Target SLO          : {SLO_TARGET:.4f}%")
        
        if availability >= SLO_TARGET:
            print("Result: [PASS] SLO Met! Excellent work.")
        else:
            print("Result: [FAIL] SLO Violated. Check error budget.")
            
    except Exception as e:
        print(f"Error occurred: {e}")
        print("Hint: Check your AWS credentials and ALB_NAME.")

if __name__ == '__main__':
    main()
