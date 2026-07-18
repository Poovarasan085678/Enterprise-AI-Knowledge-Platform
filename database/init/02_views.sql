-- ─────────────────────────────────────────────
-- Useful database views for analytics
-- ─────────────────────────────────────────────

-- Document processing summary view
CREATE OR REPLACE VIEW document_summary AS
SELECT
    d.id,
    d.original_filename,
    d.file_type,
    d.file_size,
    d.status,
    d.uploaded_by,
    COUNT(DISTINCT c.id) AS chunk_count,
    COUNT(DISTINCT e.id) AS embedding_count,
    d.created_at
FROM documents d
LEFT JOIN chunks c ON c.document_id = d.id
LEFT JOIN embeddings e ON e.document_id = d.id
GROUP BY d.id;

-- User activity summary view
CREATE OR REPLACE VIEW user_activity AS
SELECT
    u.id,
    u.username,
    u.email,
    u.role,
    COUNT(DISTINCT d.id) AS total_documents,
    COUNT(DISTINCT cs.id) AS total_sessions,
    COUNT(DISTINCT cm.id) AS total_messages,
    u.created_at
FROM users u
LEFT JOIN documents d ON d.uploaded_by = u.id
LEFT JOIN chat_sessions cs ON cs.user_id = u.id
LEFT JOIN chat_messages cm ON cm.session_id = cs.id
GROUP BY u.id;

-- Evaluation trends view
CREATE OR REPLACE VIEW evaluation_trends AS
SELECT
    DATE(created_at) AS date,
    COUNT(*) AS total_evaluations,
    AVG(faithfulness_score) AS avg_faithfulness,
    AVG(relevance_score) AS avg_relevance,
    SUM(hallucination_flag) AS hallucination_count,
    AVG(latency_ms) AS avg_latency_ms
FROM evaluations
GROUP BY DATE(created_at)
ORDER BY date DESC;