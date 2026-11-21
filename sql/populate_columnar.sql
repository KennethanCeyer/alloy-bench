-- Populate AlloyDB Columnar Engine explicitly for deterministic benchmarking
-- (In production, google_columnar_engine.enable_auto_columnarization populates hot columns automatically.)

SELECT google_columnar_engine_add(
    relation => 'order_lineitems',
    columns  => 'order_id,product_id,quantity,extended_price,discount,tax,return_flag,line_status,ship_date,ship_mode'
);

SELECT google_columnar_engine_add(
    relation => 'orders',
    columns  => 'order_id,customer_id,order_date,order_status,total_amount,channel'
);

SELECT google_columnar_engine_add(
    relation => 'customers',
    columns  => 'customer_id,region,segment,tier'
);

SELECT database_name, schema_name, relation_name, status,
       pg_size_pretty(size) AS columnar_size,
       block_count_in_cc, total_block_count, invalid_block_count
FROM g_columnar_relations
ORDER BY size DESC;
