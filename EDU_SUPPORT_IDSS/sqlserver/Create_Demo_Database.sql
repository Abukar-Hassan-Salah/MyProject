/* Execute inside SSMS 18 as a user authorized to create local demo databases.
   WARNING: This creates a database named EDU_SUPPORT_DEMO.
   It does not delete or modify other databases. */
IF DB_ID(N'EDU_SUPPORT_DEMO') IS NULL
BEGIN
    CREATE DATABASE EDU_SUPPORT_DEMO;
END;
GO
-- Once created, launch the Python app with IDSS_SQLSERVER_SERVER configured.
-- The application creates its own education demo tables on first startup.
SELECT name FROM sys.databases WHERE name = N'EDU_SUPPORT_DEMO';
GO
