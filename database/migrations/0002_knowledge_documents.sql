-- 0002_knowledge_documents: uploaded knowledge documents, their chunks and ingestion jobs.
-- Additive only. Each table carries tenant_id inline and a tenant policy (D1).

CREATE TABLE knowledge_documents (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    title varchar(300) NOT NULL,
    filename varchar(300) NOT NULL,
    file_type varchar(16) NOT NULL,
    size_bytes integer NOT NULL DEFAULT 0,
    content_hash varchar(64) NOT NULL,
    storage_key varchar(500) NOT NULL,
    category varchar(32) NOT NULL DEFAULT 'other',
    status varchar(32) NOT NULL DEFAULT 'queued',
    version integer NOT NULL DEFAULT 1,
    chunk_count integer NOT NULL DEFAULT 0,
    error text NOT NULL DEFAULT '',
    extracted_text text NOT NULL DEFAULT '',
    uploaded_by varchar(200) NOT NULL DEFAULT '',
    UNIQUE (tenant_id, content_hash),
    tenant_id uuid NOT NULL REFERENCES tenants(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_knowledge_documents_tenant_status ON knowledge_documents (tenant_id, status);
CREATE INDEX ix_knowledge_documents_tenant_id ON knowledge_documents (tenant_id);
CREATE TRIGGER trg_knowledge_documents_updated_at BEFORE UPDATE ON knowledge_documents FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TABLE document_chunks (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id uuid NOT NULL REFERENCES knowledge_documents(id),
    ordinal integer NOT NULL DEFAULT 0,
    heading varchar(300) NOT NULL DEFAULT '',
    text text NOT NULL,
    tenant_id uuid NOT NULL REFERENCES tenants(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_document_chunks_tenant_document ON document_chunks (tenant_id, document_id);
CREATE INDEX ix_document_chunks_tenant_id ON document_chunks (tenant_id);
CREATE TRIGGER trg_document_chunks_updated_at BEFORE UPDATE ON document_chunks FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TABLE ingestion_jobs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id uuid NOT NULL REFERENCES knowledge_documents(id),
    status varchar(32) NOT NULL DEFAULT 'queued',
    stage varchar(32) NOT NULL DEFAULT 'queued',
    attempts integer NOT NULL DEFAULT 0,
    error text NOT NULL DEFAULT '',
    started_at timestamptz,
    finished_at timestamptz,
    tenant_id uuid NOT NULL REFERENCES tenants(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_ingestion_jobs_tenant_status ON ingestion_jobs (tenant_id, status);
CREATE INDEX ix_ingestion_jobs_tenant_id ON ingestion_jobs (tenant_id);
CREATE TRIGGER trg_ingestion_jobs_updated_at BEFORE UPDATE ON ingestion_jobs FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE knowledge_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE knowledge_documents FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation ON knowledge_documents;
CREATE POLICY tenant_isolation ON knowledge_documents FOR ALL USING (tenant_id = current_setting('app.tenant_id')::uuid) WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid);

ALTER TABLE document_chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE document_chunks FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation ON document_chunks;
CREATE POLICY tenant_isolation ON document_chunks FOR ALL USING (tenant_id = current_setting('app.tenant_id')::uuid) WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid);

ALTER TABLE ingestion_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE ingestion_jobs FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation ON ingestion_jobs;
CREATE POLICY tenant_isolation ON ingestion_jobs FOR ALL USING (tenant_id = current_setting('app.tenant_id')::uuid) WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid);
