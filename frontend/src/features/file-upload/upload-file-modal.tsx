import { FormEvent, useState } from "react";
import { Button, Form, Modal } from "react-bootstrap";

type Props = {
  show: boolean;
  isSubmitting: boolean;
  onClose: () => void;
  onSubmit: (title: string, file: File) => Promise<boolean>;
  onValidationError: (message: string) => void;
};

export function UploadFileModal({
  show,
  isSubmitting,
  onClose,
  onSubmit,
  onValidationError,
}: Props) {
  const [title, setTitle] = useState("");
  const [file, setFile] = useState<File | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const normalizedTitle = title.trim();
    if (!normalizedTitle || !file) {
      onValidationError("Укажите название и выберите файл");
      return;
    }
    if (await onSubmit(normalizedTitle, file)) {
      setTitle("");
      setFile(null);
      onClose();
    }
  }

  return (
    <Modal show={show} onHide={onClose} centered>
      <Form onSubmit={handleSubmit}>
        <Modal.Header closeButton><Modal.Title>Добавить файл</Modal.Title></Modal.Header>
        <Modal.Body>
          <Form.Group className="mb-3">
            <Form.Label>Название</Form.Label>
            <Form.Control value={title} maxLength={255} onChange={(event) => setTitle(event.target.value)} placeholder="Например, Договор с подрядчиком" />
          </Form.Group>
          <Form.Group>
            <Form.Label>Файл</Form.Label>
            <Form.Control type="file" onChange={(event) => setFile((event.target as HTMLInputElement).files?.[0] ?? null)} />
          </Form.Group>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="outline-secondary" onClick={onClose}>Отмена</Button>
          <Button type="submit" disabled={isSubmitting}>{isSubmitting ? "Загрузка..." : "Сохранить"}</Button>
        </Modal.Footer>
      </Form>
    </Modal>
  );
}
