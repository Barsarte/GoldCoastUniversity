CREATE DATABASE IF NOT EXISTS student_portal
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE student_portal;

CREATE TABLE IF NOT EXISTS students (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  image VARCHAR(255) NOT NULL,
  firstname VARCHAR(100) NOT NULL,
  middlename VARCHAR(100) NOT NULL DEFAULT '',
  lastname VARCHAR(100) NOT NULL,
  email VARCHAR(254) NOT NULL,
  dob DATE NOT NULL,
  gender ENUM('male', 'female') NOT NULL,
  phone VARCHAR(32) NOT NULL,
  address TEXT NOT NULL,
  state VARCHAR(100) NOT NULL,
  lga VARCHAR(100) NOT NULL,
  nextofkin VARCHAR(200) NOT NULL,
  exam_score SMALLINT UNSIGNED NOT NULL,
  status ENUM('admitted', 'undecided', 'rejected') NOT NULL DEFAULT 'undecided',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
