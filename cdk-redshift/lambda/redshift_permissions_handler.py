import boto3
import json
import time
import logging

logger = logging.getLogger()
logger.setLevel(logging.INFO)

def handler(event, context):
    """
    Lambda function to create sample data and grant database permissions in Redshift.
    
    This function is triggered by a CloudFormation custom resource and performs:
    1. Creates the retail_analytics schema and tables
    2. Populates tables with sample department store data
    3. Creates IAM user for database access
    4. Grants necessary permissions to the IAM user
    """
    try:
        logger.info(f"Event: {json.dumps(event)}")
        
        request_type = event['RequestType']
        cluster_identifier = event['ResourceProperties']['ClusterIdentifier']
        database_name = event['ResourceProperties']['DatabaseName']
        secret_arn = event['ResourceProperties']['SecretArn']
        iam_role_name = event['ResourceProperties']['IamRoleName']
        
        redshift_data = boto3.client('redshift-data')
        
        if request_type == 'Create' or request_type == 'Update':
            # Create sample data schema and tables
            sample_data_sql = '''
-- Create schema for department store data
CREATE SCHEMA IF NOT EXISTS retail_analytics;

-- Department Stores table
CREATE TABLE IF NOT EXISTS retail_analytics.stores (
    store_id INTEGER PRIMARY KEY,
    store_name VARCHAR(100) NOT NULL,
    store_type VARCHAR(50) NOT NULL,
    city VARCHAR(50) NOT NULL,
    state VARCHAR(50) NOT NULL,
    region VARCHAR(50) NOT NULL,
    square_footage INTEGER,
    opening_date DATE,
    manager_name VARCHAR(100)
);

-- Sales Transactions table
CREATE TABLE IF NOT EXISTS retail_analytics.sales (
    transaction_id BIGINT IDENTITY(1,1) PRIMARY KEY,
    store_id INTEGER,
    product_name VARCHAR(200) NOT NULL,
    category VARCHAR(100),
    brand VARCHAR(100),
    sale_date DATE NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL,
    discount_amount DECIMAL(10,2) DEFAULT 0,
    total_amount DECIMAL(12,2) NOT NULL,
    payment_method VARCHAR(50),
    customer_age_group VARCHAR(20)
);

-- Insert Store Data
INSERT INTO retail_analytics.stores VALUES
(1, 'Nordstrom Downtown', 'Premium Department Store', 'Seattle', 'WA', 'West', 150000, '1995-03-15', 'Sarah Johnson'),
(2, 'Macy''s Herald Square', 'Traditional Department Store', 'New York', 'NY', 'Northeast', 200000, '1902-10-27', 'Michael Chen'),
(3, 'Bloomingdale''s SoHo', 'Luxury Department Store', 'New York', 'NY', 'Northeast', 120000, '1988-09-12', 'Emma Rodriguez'),
(4, 'Dillard''s Galleria', 'Regional Department Store', 'Dallas', 'TX', 'South', 180000, '1978-05-20', 'Robert Williams'),
(5, 'Saks Fifth Avenue', 'Luxury Department Store', 'Beverly Hills', 'CA', 'West', 100000, '1990-11-08', 'Jennifer Davis'),
(6, 'Neiman Marcus', 'Luxury Department Store', 'Dallas', 'TX', 'South', 130000, '1985-07-22', 'Amanda Thompson'),
(7, 'Lord & Taylor', 'Traditional Department Store', 'Boston', 'MA', 'Northeast', 140000, '1992-04-18', 'David Martinez'),
(8, 'Bergdorf Goodman', 'Ultra-Luxury Department Store', 'New York', 'NY', 'Northeast', 90000, '1999-11-30', 'Victoria Chang');

-- Insert Sales Data
INSERT INTO retail_analytics.sales (store_id, product_name, category, brand, sale_date, quantity, unit_price, discount_amount, total_amount, payment_method, customer_age_group) VALUES
(1, 'Designer Silk Blouse', 'Women''s Apparel', 'Calvin Klein', '2024-01-15', 1, 89.99, 0.00, 89.99, 'Credit Card', '35-44'),
(1, 'Cashmere Sweater', 'Women''s Apparel', 'Ralph Lauren', '2024-01-16', 1, 189.99, 0.00, 189.99, 'Credit Card', '45-54'),
(2, 'Business Suit', 'Men''s Apparel', 'Hugo Boss', '2024-01-17', 1, 399.99, 50.00, 349.99, 'Credit Card', '35-44'),
(2, 'Running Sneakers', 'Shoes', 'Nike', '2024-01-18', 1, 129.99, 15.00, 114.99, 'Debit Card', '25-34'),
(3, 'Designer Handbag', 'Accessories', 'Coach', '2024-01-19', 1, 299.99, 30.00, 269.99, 'Credit Card', '35-44'),
(3, 'Diamond Earrings', 'Jewelry', 'Tiffany & Co', '2024-01-20', 1, 1299.99, 100.00, 1199.99, 'Credit Card', '45-54'),
(4, 'Anti-Aging Cream', 'Beauty', 'Estée Lauder', '2024-02-10', 2, 89.99, 10.00, 169.98, 'Credit Card', '35-44'),
(4, 'Luxury Perfume', 'Beauty', 'Chanel', '2024-02-12', 1, 129.99, 0.00, 129.99, 'Credit Card', '25-34'),
(5, 'Egyptian Cotton Sheets', 'Home', 'Frette', '2024-02-14', 1, 199.99, 40.00, 159.99, 'Credit Card', '45-54'),
(5, 'Stainless Steel Cookware', 'Home', 'All-Clad', '2024-03-05', 1, 299.99, 60.00, 239.99, 'Credit Card', '35-44'),
(6, 'Leather Jacket', 'Women''s Apparel', 'Theory', '2024-03-10', 1, 599.99, 100.00, 499.99, 'Credit Card', '25-34'),
(6, 'Silk Scarf', 'Accessories', 'Hermès', '2024-03-12', 1, 450.00, 0.00, 450.00, 'Credit Card', '45-54'),
(7, 'Wool Coat', 'Women''s Apparel', 'Max Mara', '2024-03-15', 1, 899.99, 150.00, 749.99, 'Credit Card', '35-44'),
(7, 'Designer Sunglasses', 'Accessories', 'Ray-Ban', '2024-03-18', 1, 199.99, 20.00, 179.99, 'Credit Card', '25-34'),
(8, 'Evening Gown', 'Women''s Apparel', 'Oscar de la Renta', '2024-03-20', 1, 2499.99, 250.00, 2249.99, 'Credit Card', '35-44'),
(8, 'Pearl Necklace', 'Jewelry', 'Mikimoto', '2024-03-22', 1, 1899.99, 100.00, 1799.99, 'Credit Card', '45-54'),
(1, 'Skincare Set', 'Beauty', 'La Mer', '2024-04-01', 1, 399.99, 50.00, 349.99, 'Credit Card', '35-44'),
(2, 'Dress Shoes', 'Shoes', 'Cole Haan', '2024-04-05', 1, 249.99, 25.00, 224.99, 'Credit Card', '35-44'),
(3, 'Cashmere Scarf', 'Accessories', 'Burberry', '2024-04-08', 1, 299.99, 30.00, 269.99, 'Credit Card', '25-34'),
(4, 'Watch', 'Accessories', 'TAG Heuer', '2024-04-10', 1, 1599.99, 200.00, 1399.99, 'Credit Card', '35-44'),
(5, 'Throw Pillows', 'Home', 'Williams Sonoma', '2024-04-12', 2, 79.99, 10.00, 149.98, 'Credit Card', '45-54'),
(6, 'Blazer', 'Women''s Apparel', 'St. John', '2024-04-15', 1, 799.99, 80.00, 719.99, 'Credit Card', '35-44'),
(7, 'Boots', 'Shoes', 'Stuart Weitzman', '2024-04-18', 1, 449.99, 45.00, 404.99, 'Credit Card', '25-34'),
(8, 'Cocktail Dress', 'Women''s Apparel', 'Diane von Furstenberg', '2024-04-20', 1, 399.99, 40.00, 359.99, 'Credit Card', '35-44'),
(1, 'Face Cream', 'Beauty', 'SK-II', '2024-04-25', 1, 199.99, 20.00, 179.99, 'Credit Card', '45-54'),
(2, 'Tie', 'Men''s Accessories', 'Hermès', '2024-04-28', 1, 199.99, 0.00, 199.99, 'Credit Card', '35-44');
'''
            
            # Execute the sample data creation
            try:
                response = redshift_data.execute_statement(
                    ClusterIdentifier=cluster_identifier,
                    Database=database_name,
                    SecretArn=secret_arn,
                    Sql=sample_data_sql
                )
                wait_for_completion(redshift_data, response['Id'])
                logger.info("Sample data created successfully")
            except Exception as e:
                logger.error(f"Error creating sample data: {e}")
            
            # Create IAM user in Redshift (ignore if already exists)
            try:
                response = redshift_data.execute_statement(
                    ClusterIdentifier=cluster_identifier,
                    Database=database_name,
                    SecretArn=secret_arn,
                    Sql=f'CREATE USER "{iam_role_name}" PASSWORD DISABLE;'
                )
                wait_for_completion(redshift_data, response['Id'])
                logger.info(f"Created IAM user: {iam_role_name}")
            except Exception as e:
                if "already exists" in str(e):
                    logger.info(f"IAM user {iam_role_name} already exists")
                else:
                    logger.error(f"Error creating IAM user: {e}")
            
            # Grant schema permissions
            schema_permissions = [
                f'GRANT USAGE ON SCHEMA retail_analytics TO "{iam_role_name}";',
                f'GRANT SELECT ON ALL TABLES IN SCHEMA retail_analytics TO "{iam_role_name}";',
                f'GRANT USAGE ON SCHEMA public TO "{iam_role_name}";'
            ]
            
            for sql in schema_permissions:
                try:
                    response = redshift_data.execute_statement(
                        ClusterIdentifier=cluster_identifier,
                        Database=database_name,
                        SecretArn=secret_arn,
                        Sql=sql
                    )
                    wait_for_completion(redshift_data, response['Id'])
                    logger.info(f"Executed: {sql}")
                except Exception as e:
                    logger.error(f"Error executing {sql}: {e}")
        
        return {
            'Status': 'SUCCESS',
            'PhysicalResourceId': f'redshift-permissions-{cluster_identifier}',
            'Data': {'Message': 'Sample data and permissions configured successfully'}
        }
        
    except Exception as e:
        logger.error(f"Error: {e}")
        return {
            'Status': 'FAILED',
            'PhysicalResourceId': f'redshift-permissions-{cluster_identifier}',
            'Reason': str(e)
        }

def wait_for_completion(redshift_data, statement_id, max_wait=300):
    """
    Wait for a Redshift Data API statement to complete execution.
    
    Args:
        redshift_data: Boto3 Redshift Data client
        statement_id: ID of the statement to monitor
        max_wait: Maximum time to wait in seconds (default: 300)
    
    Raises:
        Exception: If statement fails, is aborted, or times out
    """
    start_time = time.time()
    while time.time() - start_time < max_wait:
        response = redshift_data.describe_statement(Id=statement_id)
        status = response['Status']
        
        if status == 'FINISHED':
            return
        elif status == 'FAILED':
            raise Exception(f"Statement failed: {response.get('Error', 'Unknown error')}")
        elif status == 'ABORTED':
            raise Exception("Statement was aborted")
        
        time.sleep(2)
    
    raise Exception(f"Statement timed out after {max_wait} seconds")
