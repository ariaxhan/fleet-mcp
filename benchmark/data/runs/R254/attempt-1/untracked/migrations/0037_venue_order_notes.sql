-- Preserve self-serve order details, including the kit shipping address.
ALTER TABLE venues ADD COLUMN notes TEXT;
