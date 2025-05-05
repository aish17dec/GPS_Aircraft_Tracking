# GPS_Aircraft_Tracking
1. Add Data Ingestion python code in AWS Lambda
2. Deploy and Test
3. Update IAM Role to publish events on Event Bridge (full access)
4. Create a rule in EventBridge to capture events published by DataIngestion function
5. Monitor if the rules are getting correctly matched or not with published events
6. Add Data Processing Lamda
7. Attach Role to write to Dynamo DB
8. Attach a role to data processing lambda to be invoked by event bridge
9. Create Dynamo DB and add partion and sort key
10. Test Data Processing Lambda with test data, data should be ingested in dynamo db
11. Run Data ingestion lambda, it will run the entire flow and data from opensky will be injested into dynamo db

# Hosting frontend on ec2 instance
1. Create aws linux instance allowing tcp and http networking
2. Start the instance
3. Connect to Ec2 instance
4. Install nginx : sudo yum install nginx -y -- command to install nginx
5. Go to path where index.html is present : cd /usr/share/nginx/html/ --path where nginx index.html is saved
6. Edit the index.html
7. Restart nginx : sudo systemctl restart nginx  -- restart nginx
8. Check status of nginx : sudo systemctl status nginx 
9. To check logs for nginx : sudo tail -f /var/log/nginx/error.log -- tail logs for nginx 
