"use client";

import { useState } from "react";
import { Alert, Button, Card, Col, Container, Row } from "react-bootstrap";

import { useDashboard } from "../features/dashboard/use-dashboard";
import { UploadFileModal } from "../features/file-upload/upload-file-modal";
import { AlertsTable } from "../widgets/alerts-table";
import { FilesTable } from "../widgets/files-table";

export default function Page() {
  const [showModal, setShowModal] = useState(false);
  const dashboard = useDashboard();

  return (
    <Container fluid className="py-4 px-4 bg-light min-vh-100">
      <Row className="justify-content-center"><Col xxl={10} xl={11}>
        <Card className="shadow-sm border-0 mb-4"><Card.Body className="p-4">
          <div className="d-flex justify-content-between align-items-start gap-3 flex-wrap">
            <div><h1 className="h3 mb-2">Управление файлами</h1><p className="text-secondary mb-0">Загрузка файлов, просмотр статусов обработки и ленты алертов.</p></div>
            <div className="d-flex gap-2"><Button variant="outline-secondary" onClick={() => void dashboard.refresh()}>Обновить</Button><Button onClick={() => setShowModal(true)}>Добавить файл</Button></div>
          </div>
        </Card.Body></Card>

        {dashboard.error ? <Alert variant="danger" className="shadow-sm">{dashboard.error}</Alert> : null}
        <FilesTable files={dashboard.files} isLoading={dashboard.isLoading} />
        <AlertsTable alerts={dashboard.alerts} isLoading={dashboard.isLoading} />
      </Col></Row>

      <UploadFileModal
        show={showModal}
        isSubmitting={dashboard.isSubmitting}
        onClose={() => setShowModal(false)}
        onSubmit={dashboard.submit}
        onValidationError={dashboard.setError}
      />
    </Container>
  );
}
