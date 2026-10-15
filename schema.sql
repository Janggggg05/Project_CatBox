-- CatBox database schema
-- Run once:  mysql -u root -p < schema.sql

CREATE DATABASE IF NOT EXISTS catbox_post
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE catbox_post;

CREATE TABLE IF NOT EXISTS parcels (
    tracking_number VARCHAR(32)  NOT NULL PRIMARY KEY,
    receiver_name   VARCHAR(255),
    parcel_status   VARCHAR(64),
    last_update     DATETIME NULL,
    carrier_name    VARCHAR(64)
);
