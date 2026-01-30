# プロバイダー設定: AWSを使用することを宣言
terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 4.0"
    }
  }
}

provider "aws" {
  region = "ap-northeast-1" # 東京リージョン
}

# 1. セキュリティグループの定義
# HTTP(80)とSSH(22)を許可する
resource "aws_security_group" "web_sg" {
  name        = "sre-practice-web-sg"
  description = "Allow HTTP and SSH inbound traffic"

  ingress {
    description = "HTTP from VPC"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "SSH from MyIP"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    # セキュリティのため、本来は自分のIPのみに絞るべきです
    cidr_blocks = ["0.0.0.0/0"] 
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "SRE-Practice-SG"
  }
}

# 2. EC2インスタンスの定義
resource "aws_instance" "web_server" {
  # Amazon Linux 2 Kernel 5.10 AMI (ap-northeast-1), 2023/XX時点のダミーID
  # 実際には `aws ec2 describe-images` 等で最新のAMI IDを確認して設定してください
  ami           = "ami-0bba69335379e17f8" 
  instance_type = "t2.micro"

  # 作成したセキュリティグループを紐付け
  vpc_security_group_ids = [aws_security_group.web_sg.id]

  # UserData: 起動時に実行されるスクリプト
  # ApacheをインストールしてHello Worldページを作成
  user_data = <<-EOF
              #!/bin/bash
              yum update -y
              yum install -y httpd
              systemctl start httpd
              systemctl enable httpd
              echo "<h1>Hello from Terraform SRE Server</h1>" > /var/www/html/index.html
              EOF

  tags = {
    Name = "SRE-Practice-Web"
  }
}

# 3. 出力設定: 作成されたサーバーのパブリックIPを表示
output "web_server_public_ip" {
  value       = aws_instance.web_server.public_ip
  description = "The public IP of the web server"
}
