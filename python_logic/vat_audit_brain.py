import pandas as pd
from google.cloud import bigquery
import os

# 1. AUTHENTICATION: Direct link to your Service Account key
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "shopify-1-april-039a15bd4927.json"

# 2. CONFIGURATION: Setting the target paths
project_id = "shopify-1-april"
dataset_id = "dbt_hhsu" 
client = bigquery.Client(project=project_id) # Explicit project helps avoid 403s

def run_vat_audit():
    # 3. DATA FETCH: Querying your dbt-created table
    table_path = f"{project_id}.{dataset_id}.stg_vat_audit"
    query = f"SELECT * FROM `{table_path}`"
    
    try:
        # job_config is now simplified since the path is verified
        df = client.query(query).to_dataframe()
    except Exception as e:
        print(f"❌ Handshake Failed: {e}")
        return

    print(f"\n--- Starting Audit on {len(df)} SaaS Transactions ---")

    # 4. COMPLIANCE LOGIC (The Brain)
    def check_compliance(row):
        audit_regions = ['IE', 'DE', 'GB', 'FR']
        
        if row['country_code'] in audit_regions:
            # Check for B2B Reverse Charge issues (0% tax but no VAT number)
            if row['actual_tax'] == 0 and (pd.isna(row['vat_number']) or row['vat_number'] == ''):
                return "FLAG: 0% Tax but No VAT Number"
            
            # Check for Tax Calculation variances compared to expectation
            if row['tax_variance'] != 0:
                return f"FLAG: Tax Variance of {row['tax_variance']}"

        return "PASS"

    df['audit_result'] = df.apply(check_compliance, axis=1)

    # 5. OUTPUT: Display discrepancies
    discrepancies = df[df['audit_result'] != "PASS"]
    
    if not discrepancies.empty:
        print("\n🚨 ATTENTION: The following transactions require review:")
        print(discrepancies[['transaction_id', 'country_code', 'net_amount', 'audit_result']])
    else:
        print("\n✅ SUCCESS: All transactions passed the compliance check.")
    
    # 6. WRITE BACK: Upload the results to BigQuery
    print(f"\n🚀 Uploading results to BigQuery...")
    
    # This creates a new table (or replaces it if it already exists)
    try:
        destination_table = f"{dataset_id}.fct_audit_results"
        df.to_gbq(destination_table, project_id=project_id, if_exists='replace')
        print(f"✅ Successfully created: {destination_table}")
    except Exception as e:
        # If this fails, you might need to install 'pandas-gbq'
        print(f"❌ Upload failed: {e}")

if __name__ == "__main__":
    run_vat_audit()