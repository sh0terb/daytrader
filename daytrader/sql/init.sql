-- DayTrader Database Initialization Script for PostgreSQL
-- This script creates the necessary tables and populates initial data

-- Drop existing tables if they exist
DROP TABLE IF EXISTS quote CASCADE;
DROP TABLE IF EXISTS holding CASCADE;
DROP TABLE IF EXISTS account CASCADE;
DROP TABLE IF EXISTS accountprofile CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS keygen CASCADE;

-- Create KEYGEN table
CREATE TABLE keygen (
    tableName VARCHAR(255) NOT NULL,
    counter INTEGER NOT NULL,
    PRIMARY KEY (tableName)
);

-- Create ACCOUNTPROFILE table
CREATE TABLE accountprofile (
    userID VARCHAR(255) NOT NULL,
    password VARCHAR(255) NOT NULL,
    fullName VARCHAR(255),
    address VARCHAR(255),
    email VARCHAR(255),
    creditCard VARCHAR(255),
    balance DOUBLE PRECISION,
    PRIMARY KEY (userID)
);

-- Create ACCOUNT table
CREATE TABLE account (
    accountID INTEGER NOT NULL,
    profile_userID VARCHAR(255),
    creationDate TIMESTAMP,
    openBalance DOUBLE PRECISION,
    logoutCount INTEGER,
    loginCount INTEGER,
    lastLogin TIMESTAMP,
    sessionID VARCHAR(255),
    PRIMARY KEY (accountID),
    FOREIGN KEY (profile_userID) REFERENCES accountprofile(userID)
);

-- Create QUOTE table
CREATE TABLE quote (
    symbol VARCHAR(255) NOT NULL,
    companyName VARCHAR(255),
    volume INTEGER,
    price DOUBLE PRECISION,
    high DOUBLE PRECISION,
    low DOUBLE PRECISION,
    open1 DOUBLE PRECISION,
    previousClose DOUBLE PRECISION,
    change1 DOUBLE PRECISION,
    changePercent DOUBLE PRECISION,
    PRIMARY KEY (symbol)
);

-- Create ORDERS table
CREATE TABLE orders (
    orderID INTEGER NOT NULL,
    account_accountID INTEGER,
    symbol VARCHAR(255),
    orderFee DOUBLE PRECISION,
    completionTime TIMESTAMP,
    execTime TIMESTAMP,
    price DOUBLE PRECISION,
    orderType VARCHAR(255),
    orderStatus VARCHAR(255),
    quantity DOUBLE PRECISION,
    holding_holdingID INTEGER,
    PRIMARY KEY (orderID),
    FOREIGN KEY (account_accountID) REFERENCES account(accountID),
    FOREIGN KEY (symbol) REFERENCES quote(symbol)
);

-- Create HOLDING table
CREATE TABLE holding (
    holdingID INTEGER NOT NULL,
    account_accountID INTEGER,
    purchaseDate TIMESTAMP,
    holdingID_idx INTEGER,
    quantity DOUBLE PRECISION,
    purchasePrice DOUBLE PRECISION,
    symbol VARCHAR(255),
    PRIMARY KEY (holdingID),
    FOREIGN KEY (account_accountID) REFERENCES account(accountID),
    FOREIGN KEY (symbol) REFERENCES quote(symbol)
);

-- Insert initial keygen values
INSERT INTO keygen (tableName, counter) VALUES ('account', 0);
INSERT INTO keygen (tableName, counter) VALUES ('order', 0);
INSERT INTO keygen (tableName, counter) VALUES ('holding', 0);

-- Insert sample stock quotes
INSERT INTO quote (symbol, companyName, volume, price, high, low, open1, previousClose, change1, changePercent) VALUES
('IBM', 'International Business Machines', 1000000, 125.50, 127.00, 124.00, 124.50, 124.00, 1.50, 1.21),
('ORCL', 'Oracle Corporation', 2000000, 78.25, 79.50, 77.00, 77.50, 77.00, 1.25, 1.62),
('GOOGL', 'Alphabet Inc.', 500000, 2850.00, 2875.00, 2825.00, 2830.00, 2825.00, 25.00, 0.89),
('AMZN', 'Amazon.com Inc.', 800000, 3350.75, 3380.00, 3320.00, 3325.00, 3320.00, 30.75, 0.93),
('MSFT', 'Microsoft Corporation', 1500000, 285.00, 288.00, 283.00, 284.00, 283.00, 2.00, 0.71),
('AAPL', 'Apple Inc.', 2500000, 145.50, 147.00, 144.00, 144.50, 144.00, 1.50, 1.04),
('TSLA', 'Tesla Inc.', 3000000, 725.00, 740.00, 715.00, 720.00, 715.00, 10.00, 1.40),
('META', 'Meta Platforms Inc.', 1200000, 330.25, 335.00, 328.00, 329.00, 328.00, 2.25, 0.69),
('NVDA', 'NVIDIA Corporation', 1800000, 475.50, 485.00, 470.00, 472.00, 470.00, 5.50, 1.17),
('NFLX', 'Netflix Inc.', 600000, 485.75, 492.00, 480.00, 482.00, 480.00, 5.75, 1.20);

-- Insert sample user profiles
INSERT INTO accountprofile (userID, password, fullName, address, email, creditCard, balance) VALUES
('uid0', 'password', 'Test User 0', '123 Test Street', 'user0@daytrader.com', '1234567890123456', 100000.00),
('uid1', 'password', 'Test User 1', '456 Test Avenue', 'user1@daytrader.com', '2345678901234567', 100000.00),
('admin', 'admin', 'Administrator', '789 Admin Boulevard', 'admin@daytrader.com', '3456789012345678', 1000000.00);

-- Insert sample accounts
INSERT INTO account (accountID, profile_userID, creationDate, openBalance, logoutCount, loginCount, lastLogin, sessionID) VALUES
(0, 'uid0', CURRENT_TIMESTAMP, 100000.00, 0, 0, NULL, NULL),
(1, 'uid1', CURRENT_TIMESTAMP, 100000.00, 0, 0, NULL, NULL),
(100, 'admin', CURRENT_TIMESTAMP, 1000000.00, 0, 0, NULL, NULL);

-- Create indexes for better performance
CREATE INDEX idx_account_profile ON account(profile_userID);
CREATE INDEX idx_orders_account ON orders(account_accountID);
CREATE INDEX idx_orders_symbol ON orders(symbol);
CREATE INDEX idx_holding_account ON holding(account_accountID);
CREATE INDEX idx_holding_symbol ON holding(symbol);

COMMIT;
