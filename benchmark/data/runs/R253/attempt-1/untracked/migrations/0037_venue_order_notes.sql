-- Preserve self-serve fulfillment details, including the kit shipping address.
ALTER TABLE venues ADD COLUMN notes TEXT;
