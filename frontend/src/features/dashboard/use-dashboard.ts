import { useCallback, useEffect, useState } from "react";

import { AlertItem } from "../../entities/alert/model";
import { FileItem } from "../../entities/file/model";
import { loadDashboard, uploadFile } from "../../shared/api/client";

export function useDashboard() {
  const [files, setFiles] = useState<FileItem[]>([]);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await loadDashboard();
      setFiles(data.files);
      setAlerts(data.alerts);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Произошла ошибка");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const submit = useCallback(async (title: string, file: File) => {
    setIsSubmitting(true);
    setError(null);
    try {
      await uploadFile(title, file);
      await refresh();
      return true;
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Произошла ошибка");
      return false;
    } finally {
      setIsSubmitting(false);
    }
  }, [refresh]);

  return { files, alerts, isLoading, isSubmitting, error, refresh, submit, setError };
}
