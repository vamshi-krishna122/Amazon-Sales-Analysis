

# -- Data Ingestion Data Processing Data Storage 
# -- Download dataset from kaggel (Sales Dataset) 2M records 
# -- load this dataset usign python, 
#         -- In python you have to use oops only not functional programming
# -- Remove duplicates in the data (if you want you can create the pandas df)
# -- load this dataset to the database (RDBMS)
# -- write sql query to Find the product that is sold most in each year and price product should be greater than 10000 rs 
# -- result store in the csv file -> upload to s3 bucket 
# -- write sql query to find the total revenue per region and crete csv file and upload to s3 bucket 
# -- write sql query to find the running total of the sales and then create csv file and upload to s3 bucekt 
# -- sql query to alter the data that si prsent in the db where sales > 10000 give disoucsnt of 1 percetnag and modfiy the amount
# -- Code should be modular and reusable 


# -- create api to take file as the input 
# -- perform all opearations using fastapi



import os
import pandas as pd
import psycopg2
import csv
import boto3

hostname = 'localhost' 
database = 'postgres' 
username = 'postgres' 
pwd = 'root' 
port_id = 5432

path = os.getcwd()

def connect_db():
    conn = psycopg2.connect(
        host=hostname,
        dbname=database,
        user=username,
        password=pwd,
        port=port_id
    )
    cur = conn.cursor()
    return conn, cur

def read_csv(file_name):
    new_path = os.path.join(path, file_name)
    with open(new_path, 'r') as file:
        df = pd.read_csv(file)
        before_duplicates = len(df)
        df1 = df.drop_duplicates()
        after_duplicates = len(df1)
        print(f'Total Duplicates Found and Removed: {before_duplicates - after_duplicates}')
        return df1

def create_table(conn, cur, df):
    drop_query = 'DROP TABLE IF EXISTS Orders'
    cur.execute(drop_query)

    create_query = '''
    CREATE TABLE IF NOT EXISTS Orders (
        OrderID TEXT PRIMARY KEY,
        OrderDate DATE NOT NULL,
        Product VARCHAR(100) NOT NULL,
        Category VARCHAR(50),
        Price DECIMAL(10,2) NOT NULL,
        Quantity INT NOT NULL,
        TotalSales DECIMAL(10,2),
        CustomerName VARCHAR(100) NOT NULL,
        CustomerLocation VARCHAR(100),
        PaymentMethod VARCHAR(50),
        Status VARCHAR(50)
    )
    '''
    cur.execute(create_query)

    columns = df.columns.tolist()
    placeholders = ', '.join(['%s'] * len(columns))
    columns_joined = ', '.join(columns)

    insert_query = f'INSERT INTO Orders ({columns_joined}) VALUES ({placeholders})'

    for index, row in df.iterrows():
        values = tuple(row[col] for col in columns)
        cur.execute(insert_query, values)

    conn.commit()
    print("Data inserted successfully!")

def sql_queries(conn, cur):
    # Query 1: Most sold product per year
    sql_query = '''
    WITH sales_data AS (
        SELECT EXTRACT(year FROM OrderDate) AS sales_year,
               product,
               SUM(quantity) AS quantity
        FROM orders
        WHERE price > 500
        GROUP BY EXTRACT(year FROM OrderDate), product
    ),
    sales_result AS (
        SELECT sales_year, product, quantity,
               RANK() OVER (PARTITION BY sales_year ORDER BY quantity DESC) AS rnk
        FROM sales_data
    )
    SELECT sales_year, product, quantity
    FROM sales_result
    WHERE rnk = 1
    '''
    cur.execute(sql_query)
    query_result = cur.fetchall()

    new_path = os.path.join(path, 'result.csv')
    with open(new_path, 'w', newline='') as result_file:
        writer = csv.writer(result_file)
        writer.writerow(['Year', 'Product', 'Quantity'])
        for i in query_result:
            writer.writerow(i)
    print("Data inserted into Result.CSV file.....")

    # Query 2: Running total of sales
    sql_query2 = '''
    SELECT 
        OrderDate,
        CustomerLocation,
        Price * Quantity AS total_sales,
        SUM(Price * Quantity) OVER (ORDER BY OrderDate) AS running_total
    FROM orders
    ORDER BY OrderDate
    '''
    cur.execute(sql_query2)
    query_result = cur.fetchall()


    new_path1 = os.path.join(path, 'result1.csv')
    with open(new_path1, 'w', newline='') as result_file:
        writer = csv.writer(result_file)
        writer.writerow(['Order Date', 'Customer Location', 'Total Sales', 'Running Total'])
        for i in query_result:
            writer.writerow(i)
    print("Data inserted successfully into Result1.CSV file....")


    #Query 3 : Total revenue per region

    sql_query3='''select customerlocation,sum(price*quantity) as total_price from orders 
                group by customerlocation order by customerlocation desc'''
    
    cur.execute(sql_query3)
    query_result = cur.fetchall()    



    new_path2 = os.path.join(path, 'result2.csv')
    with open(new_path2, 'w', newline='') as result_file:
        writer = csv.writer(result_file)
        writer.writerow(['Customer Location', 'Total Price'])
        for i in query_result:
            writer.writerow(i)
    print("Data inserted successfully into Result2.CSV file....")

    # Query 4: Apply 1% discount for price > 500
    sql_query4 = '''
    UPDATE orders
    SET price = price - (price * 0.01)
    WHERE price > 500
    '''
    cur.execute(sql_query4)
    conn.commit()
    print("Data updated successfully.....")


def s3_bucket_upload():

    s3 = boto3.client('s3')

    bucket_name = 'test-bucket-csv1245'

    s3.create_bucket(Bucket=bucket_name)

    print('bucket is created')

    file_name = os.path.join(path, 'result.csv')
    file_name1 = os.path.join(path, 'result1.csv')
    file_name2 = os.path.join(path, 'result2.csv')

    s3.upload_file(file_name,bucket_name,file_name)

    print("Result File is Uploaded")

    s3.upload_file(file_name,bucket_name,file_name1)

    print("Result 1 is Uploaded")

    s3.upload_file(file_name,bucket_name,file_name2)

    print("Result 2 is Uploaded")


conn = None
cur = None

try:
    conn, cur = connect_db()

    df = read_csv('amazon.csv')
    create_table(conn, cur, df)

    sql_queries(conn, cur)
    
    s3_bucket_upload()

except Exception as e:
    print("Error:", e)
    if conn is not None:
        conn.rollback()

finally:
    if cur is not None:
        cur.close()
    if conn is not None:
        conn.close()
