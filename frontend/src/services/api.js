
const API_BASE_URL = "https://tenderiq-backend-ym6l.onrender.com";

async function sendFiles(endpoint, files, format = null) {
  if (!files || files.length === 0) {
    throw new Error("Please select at least one tender document.");
  }

  const formData = new FormData();

  files.forEach((file) => {
    formData.append("files", file);
  });

  const url = new URL(`${API_BASE_URL}${endpoint}`);

  if (format) {
    url.searchParams.set("format", format);
  }

  const response = await fetch(url, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;

    try {
      const errorData = await response.json();
      message = errorData.detail || message;
    } catch {
      // Keep the default error message.
    }

    throw new Error(
      typeof message === "string" ? message : JSON.stringify(message)
    );
  }

  return response;
}

export async function uploadTenderPack(files) {
  const response = await sendFiles("/upload-tender-pack", files);
  return response.json();
}

export async function analyzeTenderPack(files) {
  const response = await sendFiles("/analyze-tender-pack", files);
  const data = await response.json();

  // Support APIs that return JSON as a string.
  return typeof data === "string" ? JSON.parse(data) : data;
}

export async function exportTenderPack(files, format = "xlsx") {
  const response = await sendFiles(
    "/export-tender-pack",
    files,
    format
  );

  const blob = await response.blob();
  const filename = `TenderIQ_Report.${format}`;

  const downloadUrl = window.URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = downloadUrl;
  link.download = filename;

  document.body.appendChild(link);
  link.click();
  link.remove();

  window.URL.revokeObjectURL(downloadUrl);
}