ALTER TABLE BOOKING
MODIFY COLUMN status ENUM('pending','approved','rejected','confirmed')
NOT NULL DEFAULT 'pending';

ALTER TABLE PAYMENT
MODIFY COLUMN status ENUM('pending','completed','failed')
NOT NULL DEFAULT 'pending',
ADD COLUMN transaction_id VARCHAR(100) NULL UNIQUE AFTER amount,
ADD COLUMN paid_at DATETIME NULL AFTER status;

ALTER TABLE MAINTENANCE_REQ
MODIFY COLUMN status ENUM('pending','in_progress','resolved')
NOT NULL DEFAULT 'pending',
ADD COLUMN category VARCHAR(100) NOT NULL DEFAULT 'General' AFTER issue,
ADD COLUMN priority ENUM('low','medium','high','urgent')
NOT NULL DEFAULT 'medium' AFTER category,
ADD COLUMN technician_name VARCHAR(150) NULL AFTER status,
ADD COLUMN repair_cost DECIMAL(12,2) NULL AFTER technician_name,
ADD COLUMN created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
ADD COLUMN updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
ON UPDATE CURRENT_TIMESTAMP;