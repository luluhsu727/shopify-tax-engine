WITH billing AS (
    -- Now pointing directly to the live billing table
    SELECT * FROM `shopify-1-april.shopify_tax_exercise.raw_billing`
),
audit AS (
    -- Now pointing directly to the live audit table you updated
    SELECT * FROM `shopify-1-april.shopify_tax_exercise.raw_audit`
)

SELECT 
    b.transaction_id,
    b.merchant_id,
    b.country_code,
    b.net_amount,
    b.tax_amount AS actual_tax,
    a.expected_tax_amount,
    b.vat_number,
    b.product_type,
    (b.tax_amount - a.expected_tax_amount) AS tax_variance
FROM billing b
LEFT JOIN audit a ON b.transaction_id = a.transaction_id