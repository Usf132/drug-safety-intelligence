CREATE DATABASE drug_safety;
USE drug_safety;

-- 1. Ingredient
CREATE TABLE ingredient (
    id INT AUTO_INCREMENT PRIMARY KEY,
    rxcui VARCHAR(12) UNIQUE,
    name VARCHAR(200) NOT NULL
);

-- 2. Report
CREATE TABLE report (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    source VARCHAR(30) NOT NULL,
    source_id VARCHAR(20) NOT NULL,
    case_id VARCHAR(20),
    version INT,
    is_latest BOOLEAN NOT NULL,
    report_type VARCHAR(3),
    received_date DATE NOT NULL,
    event_date DATE,
    reporter_type VARCHAR(20),
    reporter_country VARCHAR(100),
    event_country VARCHAR(2),
    age_years NUMERIC(6,2),
    sex VARCHAR(3),
    weight_kg NUMERIC(8,2),
    is_serious BOOLEAN
);

-- 3. Report Event
CREATE TABLE report_event (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    report_id BIGINT NOT NULL,
    event_type VARCHAR(10) NOT NULL,
    event_name VARCHAR(500) NOT NULL,
    FOREIGN KEY (report_id) REFERENCES report(id)
);

-- 4. Name Match
CREATE TABLE name_match (
    clean_name VARCHAR(500) PRIMARY KEY,
    ingredient_id INT,
    method VARCHAR(20),
    score NUMERIC(5,2),
    status VARCHAR(10) NOT NULL,
    FOREIGN KEY (ingredient_id) REFERENCES ingredient(id)
);

-- 5. Brand
CREATE TABLE brand (
    name VARCHAR(200),
    ingredient_id INT,
    PRIMARY KEY (name, ingredient_id),
    FOREIGN KEY (ingredient_id) REFERENCES ingredient(id)
);

-- 6. Report Drug
CREATE TABLE report_drug (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    report_id BIGINT NOT NULL,
    drug_no INT NOT NULL,
    role VARCHAR(20),
    reported_name VARCHAR(500) NOT NULL,
    clean_name VARCHAR(500),
    route VARCHAR(50),
    dose VARCHAR(200),
    FOREIGN KEY (report_id) REFERENCES report(id),
    FOREIGN KEY (clean_name) REFERENCES name_match(clean_name)
);

-- 7. Label Reaction
CREATE TABLE label_reaction (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    ingredient_id INT NOT NULL,
    label_set_id VARCHAR(100),
    reaction_term VARCHAR(500) NOT NULL,
    reaction_norm VARCHAR(500) NOT NULL,
    FOREIGN KEY (ingredient_id) REFERENCES ingredient(id)
);

-- 8. Drug Class
CREATE TABLE drug_class (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(50),
    name VARCHAR(500) NOT NULL,
    class_type VARCHAR(50),
    source VARCHAR(50)
);

-- 9. Ingredient Class
CREATE TABLE ingredient_class (
    ingredient_id INT,
    class_id INT,
    PRIMARY KEY (ingredient_id, class_id),
    FOREIGN KEY (ingredient_id) REFERENCES ingredient(id),
    FOREIGN KEY (class_id) REFERENCES drug_class(id)
);
