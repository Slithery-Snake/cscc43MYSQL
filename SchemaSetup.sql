CREATE DATABASE IF NOT EXISTS csc43table;
USE csc43table;

CREATE TABLE IF NOT EXISTS tableUsers
(
    username VARCHAR(25) PRIMARY KEY,
    password VARCHAR(25) NOT NULL
    

);

CREATE TABLE IF NOT EXISTS friends (
    sender VARCHAR(25),
    recipient VARCHAR(25),
    status INT,

    FOREIGN KEY (sender) REFERENCES tableUsers(username),
    FOREIGN KEY (recipient) REFERENCES tableUsers(username),
    PRIMARY KEY (sender, recipient)
    
);


CREATE TABLE IF NOT EXISTS portfolios (
    pid INT AUTO_INCREMENT,
    owner VARCHAR(25),
    cash INT,
    PRIMARY KEY(pid,owner)
    FOREIGN KEY(owner) REFERENCES tableUsers(username)

);

CREATE TABLE IF NOT EXISTS stocklists (
    sid INT AUTO_INCREMENT,
    owner VARCHAR(25),
    is_public BOOLEAN,
    PRIMARY KEY(sid,owner),

    FOREIGN KEY(owner) REFERENCES tableUsers(username)
);

CREATE TABLE IF NOT EXISTS reviews (
    owner VARCHAR (25),
    sid INT,
    author VARCHAR(25),
    text TEXT,
    FOREIGN KEY(author) REFERENCES tableUsers(username),
    FOREIGN KEY(sid,owner) REFERENCES stocklists(sid,owner),
   
    PRIMARY KEY(owner,sid,author)
    
);

CREATE TABLE IF NOT EXISTS sharedWith (
    sid INT,
    owner VARCHAR(25),
    friend VARCHAR(25),
    FOREIGN KEY (friend) REFERENCES tableUsers(username),
    FOREIGN KEY (sid,owner) REFERENCES stocklists(sid,owner),
    PRIMARY KEY(owner, sid,friend)


);

CREATE TABLE IF NOT EXISTS stock (
    symbol VARCHAR(8),
    beta REAL,
    variance REAL,
    dirty BOOLEAN,
    startTimeCache DATE,
    endTimeCache DATE,
    PRIMARY KEY(symbol)

);

CREATE TABLE IF NOT EXISTS stockReadOnlyHistory(
    symbol VARCHAR(8),
    time DATE,
    open REAL,
    high REAL,
    low REAL,
    close REAL,
    volume INT,

    FOREIGN KEY (symbol) REFERENCES stock(symbol),
    PRIMARY KEY (symbol,time)
);

CREATE TABLE IF NOT EXISTS stockHistory(
    symbol VARCHAR(8),
    time DATE,
    open REAL,
    high REAL,
    low REAL,
    close REAL,
    volume INT,

    FOREIGN KEY (symbol) REFERENCES stock(symbol),
    PRIMARY KEY (symbol,time)
);


CREATE TABLE IF NOT EXISTS portTransaction (

    pid INT,
    owner VARCHAR(25),
    symbol varCHAR(8),
    shares INT,
    cost REAL,
    isPurchase BOOLEAN,
    time DATE,
    FOREIGN KEY (pid,owner) REFERENCES portfolios(pid,owner),
    FOREIGN KEY (symbol) REFERENCES stock(symbol),
    PRIMARY KEY(owner,pid,symbol, time)


);

CREATE TABLE IF NOT EXISTS cachedInPortofolio (
    id INT,
    BOOLEAN isFolio,
    owner VARCHAR(25),
    symbol1 varCHAR(8),
    symbol2 varChar(8),
    startTimeCache DATE,
    endTimeCache Date,
    dirty BOOLEAN,
    covariance REAL,

    FOREIGN KEY (owner) REFERENCES portfolios(owner),
    FOREIGN KEY (symbol1) REFERENCES stock(symbol),
    FOREIGN KEY (symbol2) REFERENCES stock(symbol),

    PRIMARY KEY(owner,pid,isFolio,symbol1,symbol2)
);
CREATE TABLE IF NOT EXISTS storedInPortofolio (
    pid INT,
    owner VARCHAR(25),
    symbol varCHAR(8),
    shares INT,
    FOREIGN KEY (pid,owner) REFERENCES portfolios(pid,owner),
    FOREIGN KEY (symbol) REFERENCES stock(symbol),
    PRIMARY KEY(owner,pid,symbol)


);

CREATE TABLE IF NOT EXISTS storedInStocklist (
    sid INT,
    owner VARCHAR(25),
    symbol varCHAR(8),
    shares INT,
    FOREIGN KEY (sid,owner) REFERENCES stocklists(sid,owner),
    FOREIGN KEY (symbol) REFERENCES stock(symbol),
    PRIMARY KEY(owner, sid,symbol)


);