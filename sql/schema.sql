-- Схема базы данных маркетплейса.
-- Деньги храним в копейках (как отдаёт API), цены в запросах
-- пересчитываем в рубли через представление v_sales.

CREATE TABLE IF NOT EXISTS sales (
    id              BIGSERIAL PRIMARY KEY,
    client_id       INTEGER     NOT NULL,
    gender          CHAR(1),
    purchase_date   DATE        NOT NULL,
    purchase_time   TIME        NOT NULL,
    product_id      INTEGER     NOT NULL,
    quantity        INTEGER     NOT NULL,
    price_kop       INTEGER     NOT NULL,  -- цена за единицу, копейки
    discount_kop    INTEGER     NOT NULL,  -- скидка за единицу, копейки
    total_kop       BIGINT      NOT NULL   -- итог по строке, копейки
);

-- Повторная загрузка того же дня не должна плодить дубли
CREATE UNIQUE INDEX IF NOT EXISTS ux_sales_day
    ON sales (client_id, purchase_date, purchase_time, product_id);

CREATE INDEX IF NOT EXISTS ix_sales_date  ON sales (purchase_date);
CREATE INDEX IF NOT EXISTS ix_sales_client ON sales (client_id);
CREATE INDEX IF NOT EXISTS ix_sales_product ON sales (product_id);

-- Вьюшка с деньгами в рублях — так удобнее строить дашборд
CREATE OR REPLACE VIEW v_sales AS
SELECT
    id,
    client_id,
    gender,
    purchase_date,
    purchase_time,
    product_id,
    quantity,
    price_kop    / 100.0 AS price_rub,
    discount_kop / 100.0 AS discount_rub,
    total_kop    / 100.0 AS total_rub,
    CASE WHEN discount_kop > 0 THEN 1 ELSE 0 END AS has_discount
FROM sales;
