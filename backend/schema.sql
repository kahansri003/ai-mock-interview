-- Optional: SQLAlchemy creates these tables automatically.
-- Use this file if you want to create them by hand in MySQL / phpMyAdmin.
CREATE DATABASE IF NOT EXISTS mock_interview CHARACTER SET utf8mb4;
USE mock_interview;

CREATE TABLE users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  email VARCHAR(150) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE questions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  role VARCHAR(60) NOT NULL,
  text TEXT NOT NULL,
  difficulty VARCHAR(20) DEFAULT 'easy',
  keywords VARCHAR(255) DEFAULT '',
  INDEX (role)
);

CREATE TABLE interview_sessions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  role VARCHAR(60) NOT NULL,
  started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  finished_at DATETIME NULL,
  FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE answers (
  id INT AUTO_INCREMENT PRIMARY KEY,
  session_id INT NOT NULL,
  question_id INT NOT NULL,
  transcript TEXT NOT NULL,
  duration_sec FLOAT DEFAULT 0,
  word_count INT DEFAULT 0,
  wpm FLOAT DEFAULT 0,
  filler_count INT DEFAULT 0,
  clarity FLOAT DEFAULT 0,
  confidence FLOAT DEFAULT 0,
  content FLOAT DEFAULT 0,
  overall FLOAT DEFAULT 0,
  feedback TEXT,
  better_answer TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (session_id) REFERENCES interview_sessions(id) ON DELETE CASCADE,
  FOREIGN KEY (question_id) REFERENCES questions(id)
);

-- Useful query for the progress chart (average score per session):
-- SELECT s.id, s.started_at, ROUND(AVG(a.overall),1) AS overall
-- FROM interview_sessions s JOIN answers a ON a.session_id = s.id
-- WHERE s.user_id = 1 GROUP BY s.id ORDER BY s.started_at;
