CREATE DATABASE InvoiceOperationsDB;
GO

USE InvoiceOperationsDB;
GO

CREATE TABLE InvoiceAuditLog (
    id INT IDENTITY(1,1) PRIMARY KEY,
    file_name NVARCHAR(255) NOT NULL,
    file_type NVARCHAR(20) NOT NULL,
    status NVARCHAR(50) NOT NULL,
    confidence_score FLOAT NOT NULL,
    issues_found NVARCHAR(MAX),
    reasoning NVARCHAR(MAX),
    processed_at DATETIME2 DEFAULT GETUTCDATE()
);
GO

USE master;
GO
-- Replace with a strong password before running, and set the same value in SQL_PASSWORD env var
CREATE LOGIN invoice_app_user WITH PASSWORD = 'CHANGE_ME_STRONG_PASSWORD';
GO
USE InvoiceOperationsDB;
GO
CREATE USER invoice_app_user FOR LOGIN invoice_app_user;
GO
ALTER ROLE db_owner ADD MEMBER invoice_app_user;
GO