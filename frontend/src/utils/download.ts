import api from "../services/api";

export async function downloadAuthorizedCsv(endpointUrl: string, filename: string): Promise<void> {
  const res = await api.get(endpointUrl, { responseType: "blob" });
  const blob = new Blob([res.data], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.setAttribute("download", filename);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}
