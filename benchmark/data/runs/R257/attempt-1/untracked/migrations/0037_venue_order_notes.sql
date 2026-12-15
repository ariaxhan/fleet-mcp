-- Preserve self-serve venue order details, including kit shipping address.
ALTER TABLE venues ADD COLUMN notes TEXT;
