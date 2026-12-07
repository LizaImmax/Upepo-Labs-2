#!/bin/bash

# ============================================================
# Upepo Labs — Lab 6: Pamoja Foundation Donation Portal
# EC2 Launch Template User Data Script
#
# What this script does (in plain English):
# 1. Updates the server's software packages
# 2. Installs Apache web server
# 3. Starts Apache and makes it auto-start on reboot
# 4. Fetches real instance metadata (ID, AZ, region)
#    from the EC2 metadata service
# 5. Downloads the donation portal HTML from S3
# 6. Replaces the {{INSTANCE_ID}}, {{AVAILABILITY_ZONE}},
#    and {{REGION}} placeholders with real values
# 7. Places the final HTML where Apache serves it from
#
# After this runs, every page load shows which EC2 instance
# served the request — proof that load balancing is working.
# ============================================================

# Step 1: Update packages
yum update -y

# Step 2: Install Apache web server
yum install -y httpd

# Step 3: Start Apache and enable auto-start on reboot
systemctl start httpd
systemctl enable httpd

# Step 4: Fetch EC2 instance metadata
# The metadata service at 169.254.169.254 is only accessible
# from inside an EC2 instance — this is how instances know
# who they are without any hardcoded values

TOKEN=$(curl -s -X PUT "http://169.254.169.254/latest/api/token" \
  -H "X-aws-ec2-metadata-token-ttl-seconds: 21600")

INSTANCE_ID=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" \
  http://169.254.169.254/latest/meta-data/instance-id)

AVAILABILITY_ZONE=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" \
  http://169.254.169.254/latest/meta-data/placement/availability-zone)

REGION=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" \
  http://169.254.169.254/latest/meta-data/placement/region)

# Step 5: Download the donation portal HTML from S3
# IMPORTANT: Replace YOUR-BUCKET-NAME with your actual bucket name
aws s3 cp s3://YOUR-BUCKET-NAME/donation-portal-lb.html /tmp/portal.html

# Step 6: Replace the placeholders with real metadata values
sed -i "s/{{INSTANCE_ID}}/$INSTANCE_ID/g" /tmp/portal.html
sed -i "s/{{AVAILABILITY_ZONE}}/$AVAILABILITY_ZONE/g" /tmp/portal.html
sed -i "s/{{REGION}}/$REGION/g" /tmp/portal.html

# Step 7: Move the final file to Apache's web directory
cp /tmp/portal.html /var/www/html/index.html

# Done! The portal is now live at http://YOUR-PUBLIC-IP
# Each instance will show its own ID in the instance badge
# When the load balancer distributes traffic, refreshing the
# page will show DIFFERENT instance IDs — proof it's working.

echo "Pamoja Foundation portal deployed successfully"
echo "Instance ID: $INSTANCE_ID"
echo "Availability Zone: $AVAILABILITY_ZONE"
echo "Region: $REGION"
