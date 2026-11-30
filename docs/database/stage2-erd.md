# Stage 2 ERD

Implemented in Alembic revision `20260330_0002`.

Core entities: `categories`, `brands`, `category_attributes`, `commission_plans`, `catalogue_products`, `listings`, `listing_media`, `listing_attribute_values`, `inventory_items`, `inventory_movements`, `listing_revisions`.

Money on listings: `DECIMAL(19,2)` BDT. MySQL is authoritative; search index is derived.
