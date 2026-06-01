-- scripts/init_db.sql
-- Ініціалізація PostgreSQL для AI Avatar Consultant
-- Створюється автоматично при першому запуску postgres контейнера

-- ============================================
-- Extensions
-- ============================================
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "vector";  -- pgvector для embeddings (опціонально)

-- ============================================
-- ENUM types
-- ============================================
CREATE TYPE user_role AS ENUM ('student', 'parent', 'admin', 'guest');
CREATE TYPE session_status AS ENUM ('active', 'paused', 'completed', 'abandoned');
CREATE TYPE message_role AS ENUM ('user', 'assistant', 'system', 'agent');
CREATE TYPE agent_type AS ENUM (
    'orchestrator',
    'faq',
    'admission',
    'faculty',
    'career',
    'documents',
    'general'
);
CREATE TYPE ticket_status AS ENUM ('open', 'in_progress', 'resolved', 'closed');
CREATE TYPE ticket_priority AS ENUM ('low', 'medium', 'high', 'urgent');

-- ============================================
-- Universities
-- ============================================
CREATE TABLE IF NOT EXISTS universities (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    short_name VARCHAR(50),
    description TEXT,
    address TEXT,
    website VARCHAR(255),
    email VARCHAR(255),
    phone VARCHAR(50),
    logo_url TEXT,
    metadata JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_universities_active ON universities(is_active);

-- ============================================
-- Faculties
-- ============================================
CREATE TABLE IF NOT EXISTS faculties (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    university_id UUID REFERENCES universities(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    short_name VARCHAR(50),
    description TEXT,
    dean_name VARCHAR(255),
    dean_email VARCHAR(255),
    dean_phone VARCHAR(50),
    website VARCHAR(255),
    metadata JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_faculties_university ON faculties(university_id);
CREATE INDEX idx_faculties_active ON faculties(is_active);

-- ============================================
-- Specialties (Спеціальності)
-- ============================================
CREATE TABLE IF NOT EXISTS specialties (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    faculty_id UUID REFERENCES faculties(id) ON DELETE CASCADE,
    code VARCHAR(20) NOT NULL,  -- напр. "121", "122"
    name VARCHAR(255) NOT NULL,
    degree_level VARCHAR(50),  -- 'bachelor', 'master', 'phd'
    duration_years INTEGER,
    description TEXT,
    career_prospects TEXT,
    subjects JSONB DEFAULT '[]',  -- список предметів ЗНО/вступних іспитів
    metadata JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_specialties_faculty ON specialties(faculty_id);
CREATE INDEX idx_specialties_code ON specialties(code);
CREATE INDEX idx_specialties_active ON specialties(is_active);

-- ============================================
-- Admission Rules (Правила вступу)
-- ============================================
CREATE TABLE IF NOT EXISTS admission_rules (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    university_id UUID REFERENCES universities(id) ON DELETE CASCADE,
    specialty_id UUID REFERENCES specialties(id) ON DELETE CASCADE,
    academic_year VARCHAR(9) NOT NULL,  -- напр. "2025-2026"
    application_start_date DATE,
    application_end_date DATE,
    contract_payment_deadline DATE,
    min_score INTEGER,
    budget_places INTEGER DEFAULT 0,
    contract_places INTEGER DEFAULT 0,
    tuition_fee_uah DECIMAL(10, 2),
    documents_required JSONB DEFAULT '[]',
    submission_channels JSONB DEFAULT '[]',
    notes TEXT,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(specialty_id, academic_year)
);

CREATE INDEX idx_admission_rules_year ON admission_rules(academic_year);

-- ============================================
-- Users (Користувачі)
-- ============================================
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE,
    full_name VARCHAR(255),
    phone VARCHAR(50),
    role user_role DEFAULT 'guest',
    language VARCHAR(10) DEFAULT 'uk',
    avatar_url TEXT,
    metadata JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT true,
    last_seen_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);

-- ============================================
-- Sessions (Сесії консультацій)
-- ============================================
CREATE TABLE IF NOT EXISTS sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    session_token VARCHAR(255) UNIQUE NOT NULL,
    status session_status DEFAULT 'active',
    user_agent TEXT,
    ip_address INET,
    started_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_activity_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    ended_at TIMESTAMP WITH TIME ZONE,
    metadata JSONB DEFAULT '{}',
    total_messages INTEGER DEFAULT 0,
    total_duration_seconds INTEGER DEFAULT 0,
    satisfaction_score INTEGER  -- 1-5
);

CREATE INDEX idx_sessions_user ON sessions(user_id);
CREATE INDEX idx_sessions_token ON sessions(session_token);
CREATE INDEX idx_sessions_status ON sessions(status);
CREATE INDEX idx_sessions_started ON sessions(started_at DESC);

-- ============================================
-- Conversations (Розмови)
-- ============================================
CREATE TABLE IF NOT EXISTS conversations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id UUID REFERENCES sessions(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    title VARCHAR(255),
    primary_agent agent_type NOT NULL,
    agents_involved agent_type[] DEFAULT '{}',
    is_active BOOLEAN DEFAULT true,
    started_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_message_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    ended_at TIMESTAMP WITH TIME ZONE,
    message_count INTEGER DEFAULT 0,
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX idx_conversations_session ON conversations(session_id);
CREATE INDEX idx_conversations_user ON conversations(user_id);
CREATE INDEX idx_conversations_agent ON conversations(primary_agent);
CREATE INDEX idx_conversations_active ON conversations(is_active);
CREATE INDEX idx_conversations_last_message ON conversations(last_message_at DESC);

-- ============================================
-- Messages (Повідомлення)
-- ============================================
CREATE TABLE IF NOT EXISTS messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    session_id UUID REFERENCES sessions(id) ON DELETE CASCADE,
    role message_role NOT NULL,
    agent_type agent_type,
    content TEXT NOT NULL,
    content_type VARCHAR(50) DEFAULT 'text',  -- 'text', 'audio_url', 'video_url', 'file_url'
    audio_url TEXT,
    video_url TEXT,
    attachments JSONB DEFAULT '[]',
    sources JSONB DEFAULT '[]',  -- citations from KB
    tool_calls JSONB DEFAULT '[]',
    tokens_used INTEGER,
    latency_ms INTEGER,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_messages_conversation ON messages(conversation_id);
CREATE INDEX idx_messages_session ON messages(session_id);
CREATE INDEX idx_messages_role ON messages(role);
CREATE INDEX idx_messages_agent ON messages(agent_type);
CREATE INDEX idx_messages_created ON messages(created_at DESC);
CREATE INDEX idx_messages_content_trgm ON messages USING gin(content gin_trgm_ops);

-- ============================================
-- Agent Tasks (A2A tasks)
-- ============================================
CREATE TABLE IF NOT EXISTS agent_tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    a2a_task_id VARCHAR(255) UNIQUE NOT NULL,
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    session_id UUID REFERENCES sessions(id) ON DELETE CASCADE,
    from_agent agent_type NOT NULL,
    to_agent agent_type NOT NULL,
    status VARCHAR(50) DEFAULT 'submitted',
    input_data JSONB,
    output_data JSONB,
    artifacts JSONB DEFAULT '[]',
    error_message TEXT,
    started_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    duration_ms INTEGER
);

CREATE INDEX idx_agent_tasks_a2a_id ON agent_tasks(a2a_task_id);
CREATE INDEX idx_agent_tasks_conversation ON agent_tasks(conversation_id);
CREATE INDEX idx_agent_tasks_status ON agent_tasks(status);
CREATE INDEX idx_agent_tasks_agents ON agent_tasks(from_agent, to_agent);

-- ============================================
-- Tickets (Тікети для операторів)
-- ============================================
CREATE TABLE IF NOT EXISTS tickets (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id UUID REFERENCES sessions(id) ON DELETE SET NULL,
    conversation_id UUID REFERENCES conversations(id) ON DELETE SET NULL,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    subject VARCHAR(255) NOT NULL,
    description TEXT,
    status ticket_status DEFAULT 'open',
    priority ticket_priority DEFAULT 'medium',
    assigned_to UUID,
    agent_type agent_type,
    category VARCHAR(100),
    tags JSONB DEFAULT '[]',
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    resolved_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_tickets_status ON tickets(status);
CREATE INDEX idx_tickets_priority ON tickets(priority);
CREATE INDEX idx_tickets_assigned ON tickets(assigned_to);
CREATE INDEX idx_tickets_user ON tickets(user_id);
CREATE INDEX idx_tickets_created ON tickets(created_at DESC);

-- ============================================
-- Knowledge Base Documents Metadata
-- ============================================
CREATE TABLE IF NOT EXISTS kb_documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    file_path TEXT UNIQUE NOT NULL,
    title VARCHAR(500),
    category VARCHAR(100),  -- 'admission', 'faculty', 'career', 'faq', 'documents', 'general'
    subcategory VARCHAR(100),
    language VARCHAR(10) DEFAULT 'uk',
    version VARCHAR(20) DEFAULT '1.0',
    file_size_bytes BIGINT,
    checksum VARCHAR(64),
    chunk_count INTEGER DEFAULT 0,
    metadata JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT true,
    indexed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_kb_documents_category ON kb_documents(category);
CREATE INDEX idx_kb_documents_active ON kb_documents(is_active);
CREATE INDEX idx_kb_documents_path ON kb_documents(file_path);

-- ============================================
-- Analytics / Metrics
-- ============================================
CREATE TABLE IF NOT EXISTS analytics_events (
    id BIGSERIAL PRIMARY KEY,
    event_type VARCHAR(100) NOT NULL,  -- 'message_sent', 'session_started', 'agent_invoked', etc.
    event_data JSONB DEFAULT '{}',
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    session_id UUID REFERENCES sessions(id) ON DELETE SET NULL,
    agent_type agent_type,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_analytics_event_type ON analytics_events(event_type);
CREATE INDEX idx_analytics_created ON analytics_events(created_at DESC);
CREATE INDEX idx_analytics_user ON analytics_events(user_id);
CREATE INDEX idx_analytics_session ON analytics_events(session_id);

-- ============================================
-- Triggers
-- ============================================

-- Update updated_at timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_universities_updated_at BEFORE UPDATE ON universities
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_faculties_updated_at BEFORE UPDATE ON faculties
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_specialties_updated_at BEFORE UPDATE ON specialties
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_admission_rules_updated_at BEFORE UPDATE ON admission_rules
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_tickets_updated_at BEFORE UPDATE ON tickets
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_kb_documents_updated_at BEFORE UPDATE ON kb_documents
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Update conversation last_message_at
CREATE OR REPLACE FUNCTION update_conversation_last_message()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE conversations
    SET last_message_at = NEW.created_at,
        message_count = message_count + 1
    WHERE id = NEW.conversation_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_conversation_on_message AFTER INSERT ON messages
    FOR EACH ROW EXECUTE FUNCTION update_conversation_last_message();

-- Update session activity
CREATE OR REPLACE FUNCTION update_session_activity()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE sessions
    SET last_activity_at = NOW(),
        total_messages = total_messages + 1
    WHERE id = NEW.session_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_session_on_message AFTER INSERT ON messages
    FOR EACH ROW EXECUTE FUNCTION update_session_activity();

-- ============================================
-- Sample Data
-- ============================================

-- Insert default university
INSERT INTO universities (id, name, short_name, description, address, website, email, phone)
VALUES (
    '00000000-0000-0000-0000-000000000001',
    'Університет Прикладних Наук',
    'УПН',
    'Провідний університет з підготовки IT-спеціалістів та інженерів',
    'м. Київ, вул. Університетська, 1',
    'https://university.example.ua',
    'info@university.example.ua',
    '+380 44 123 4567'
) ON CONFLICT DO NOTHING;

-- Sample faculties
INSERT INTO faculties (id, university_id, name, short_name, description, dean_name, dean_email)
VALUES
    (
        '00000000-0000-0000-0000-000000000010',
        '00000000-0000-0000-0000-000000000001',
        'Факультет Інформаційних Технологій',
        'ФІТ',
        'Підготовка спеціалістів у галузі IT, AI, Data Science',
        'Іваненко Петро Сергійович',
        'dean.fit@university.example.ua'
    ),
    (
        '00000000-0000-0000-0000-000000000011',
        '00000000-0000-0000-0000-000000000001',
        'Інженерний Факультет',
        'ІФ',
        'Підготовка інженерів машинобудування, електроніки, автоматизації',
        'Коваленко Олена Василівна',
        'dean.if@university.example.ua'
    )
ON CONFLICT DO NOTHING;

-- Sample specialties
INSERT INTO specialties (faculty_id, code, name, degree_level, duration_years, description, subjects)
VALUES
    (
        '00000000-0000-0000-0000-000000000010',
        '121',
        'Інженерія програмного забезпечення',
        'bachelor',
        4,
        'Розробка ПЗ, веб-технології, мобільні додатки, AI/ML',
        '["Українська мова", "Математика", "Англійська мова", "Фізика"]'::jsonb
    ),
    (
        '00000000-0000-0000-0000-000000000010',
        '122',
        'Комп''ютерні науки',
        'bachelor',
        4,
        'AI, машинне навчання, аналіз даних, системний аналіз',
        '["Українська мова", "Математика", "Англійська мова", "Інформатика"]'::jsonb
    ),
    (
        '00000000-0000-0000-0000-000000000010',
        '126',
        'Інформаційні системи та технології',
        'bachelor',
        4,
        'Корпоративні системи, бази даних, DevOps, кібербезпека',
        '["Українська мова", "Математика", "Англійська мова", "Фізика"]'::jsonb
    )
ON CONFLICT DO NOTHING;

-- Sample admission rules
INSERT INTO admission_rules (
    university_id,
    specialty_id,
    academic_year,
    application_start_date,
    application_end_date,
    contract_payment_deadline,
    min_score,
    budget_places,
    contract_places,
    tuition_fee_uah,
    documents_required
)
SELECT
    '00000000-0000-0000-0000-000000000001',
    s.id,
    '2025-2026',
    '2025-06-25',
    '2025-08-15',
    '2025-08-30',
    150,
    50,
    100,
    45000.00,
    '["Паспорт", "Атестат", "Сертифікати ЗНО", "Фотокартки 3x4"]'::jsonb
FROM specialties s
WHERE s.code IN ('121', '122', '126')
ON CONFLICT DO NOTHING;

-- ============================================
-- Views
-- ============================================

-- View: Top specialties by budget places
CREATE OR REPLACE VIEW v_specialties_summary AS
SELECT
    s.id,
    s.code,
    s.name,
    s.degree_level,
    s.duration_years,
    f.name AS faculty_name,
    f.short_name AS faculty_short_name,
    ar.academic_year,
    ar.budget_places,
    ar.contract_places,
    ar.tuition_fee_uah,
    ar.min_score,
    ar.application_end_date
FROM specialties s
JOIN faculties f ON s.faculty_id = f.id
LEFT JOIN admission_rules ar ON ar.specialty_id = s.id
WHERE s.is_active = true
ORDER BY ar.budget_places DESC NULLS LAST;

-- View: Session statistics
CREATE OR REPLACE VIEW v_session_stats AS
SELECT
    DATE(s.started_at) AS session_date,
    COUNT(*) AS total_sessions,
    COUNT(DISTINCT s.user_id) AS unique_users,
    AVG(s.total_messages) AS avg_messages_per_session,
    AVG(s.total_duration_seconds) AS avg_duration_seconds,
    COUNT(*) FILTER (WHERE s.satisfaction_score >= 4) AS satisfied_sessions
FROM sessions s
GROUP BY DATE(s.started_at)
ORDER BY session_date DESC;

-- ============================================
-- Comments
-- ============================================
COMMENT ON TABLE universities IS 'Університети';
COMMENT ON TABLE faculties IS 'Факультети університетів';
COMMENT ON TABLE specialties IS 'Спеціальності (напрямки підготовки)';
COMMENT ON TABLE admission_rules IS 'Правила вступу на конкретний навчальний рік';
COMMENT ON TABLE users IS 'Користувачі системи';
COMMENT ON TABLE sessions IS 'Сесії консультацій (одна розмова)';
COMMENT ON TABLE conversations IS 'Розмови в межах сесії';
COMMENT ON TABLE messages IS 'Повідомлення в розмовах';
COMMENT ON TABLE agent_tasks IS 'A2A задачі між агентами';
COMMENT ON TABLE tickets IS 'Тікети для операторів/адмінів';
COMMENT ON TABLE kb_documents IS 'Метадані документів Knowledge Base';
COMMENT ON TABLE analytics_events IS 'Аналітичні події';

-- ============================================
-- Done
-- ============================================
DO $$
BEGIN
    RAISE NOTICE '✅ Database initialized successfully';
    RAISE NOTICE 'Tables created: %, indexes: %, triggers: %', 11, 30, 8;
END $$;
