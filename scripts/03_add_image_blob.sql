-- Add BLOB column to IMAGES table for storing image data directly
ALTER TABLE IMAGES ADD (IMAGE_DATA BLOB);
