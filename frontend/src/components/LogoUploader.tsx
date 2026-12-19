import React, { useState } from "react";
import { CheckCircle2, Image as ImageIcon, Trash2, AlertCircle } from "lucide-react";

const MAX_BYTES = 2 * 1024 * 1024;
const MIN_DIM = 200;
const MAX_DIM = 4096;
const MAX_ASPECT = 5;
const ALLOWED_TYPES = ["image/png", "image/jpeg", "image/webp"];

interface LogoMeta {
  width: number;
  height: number;
  sizeKB: number;
  previewUrl: string;
}

interface LogoUploaderProps {
  existingUrl?: string | null;
  onFileValidated: (file: File | null) => void;
}

export const LogoUploader: React.FC<LogoUploaderProps> = ({ existingUrl, onFileValidated }) => {
  const [meta, setMeta] = useState<LogoMeta | null>(null);
  const [error, setError] = useState("");

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setError("");
    if (!ALLOWED_TYPES.includes(file.type)) {
      setMeta(null);
      onFileValidated(null);
      setError("Invalid file type. Upload a PNG, JPEG, or WEBP logo.");
      return;
    }

    if (file.size <= 0 || file.size > MAX_BYTES) {
      setMeta(null);
      onFileValidated(null);
      setError(`Logo size (${(file.size / (1024 * 1024)).toFixed(2)} MB) exceeds the 2 MB maximum limit.`);
      return;
    }

    const reader = new FileReader();
    reader.onload = () => {
      const dataUrl = reader.result as string;
      const img = new window.Image();
      img.onload = () => {
        const w = img.naturalWidth;
        const h = img.naturalHeight;
        if (w < MIN_DIM || h < MIN_DIM) {
          setMeta(null);
          onFileValidated(null);
          setError(
            `Low pixel clarity (${w}×${h} px). Minimum required resolution is ${MIN_DIM}×${MIN_DIM} px for crisp display.`
          );
          return;
        }
        if (w > MAX_DIM || h > MAX_DIM) {
          setMeta(null);
          onFileValidated(null);
          setError(`Image resolution (${w}×${h} px) exceeds ${MAX_DIM}×${MAX_DIM} px.`);
          return;
        }
        const ratio = Math.max(w / h, h / w);
        if (ratio > MAX_ASPECT) {
          setMeta(null);
          onFileValidated(null);
          setError(`Aspect ratio (${ratio.toFixed(1)}:1) is too wide/tall. Keep within ${MAX_ASPECT}:1.`);
          return;
        }

        setMeta({
          width: w,
          height: h,
          sizeKB: Math.round(file.size / 1024),
          previewUrl: dataUrl,
        });
        onFileValidated(file);
      };
      img.onerror = () => {
        setMeta(null);
        onFileValidated(null);
        setError("Could not decode image. File may be corrupted.");
      };
      img.src = dataUrl;
    };
    reader.readAsDataURL(file);
  };

  const clearLogo = () => {
    setMeta(null);
    setError("");
    onFileValidated(null);
  };

  const displaySrc = meta?.previewUrl || existingUrl || "";

  return (
    <div className="border rounded-3 p-3 bg-light">
      <div className="d-flex flex-wrap align-items-center gap-3">
        <div
          className="rounded-3 border bg-white d-flex align-items-center justify-content-center overflow-hidden flex-shrink-0"
          style={{ width: 76, height: 76 }}
        >
          {displaySrc ? (
            <img src={displaySrc} alt="Company Logo" style={{ width: "100%", height: "100%", objectFit: "contain" }} />
          ) : (
            <ImageIcon size={28} className="text-muted" />
          )}
        </div>

        <div className="flex-grow-1">
          <label className="form-label small fw-semibold mb-1">Company Logo (PNG, JPEG, WEBP)</label>
          <input
            type="file"
            accept="image/png,image/jpeg,image/webp"
            className="form-control form-control-sm"
            onChange={handleFileChange}
          />
          <div className="text-muted mt-1" style={{ fontSize: "0.75rem" }}>
            Min resolution: <strong>200×200 px</strong> · Max resolution: 4096×4096 px · Max size: <strong>2 MB</strong>
          </div>
        </div>

        {meta && (
          <button type="button" onClick={clearLogo} className="btn btn-sm btn-outline-danger" title="Remove selected logo">
            <Trash2 size={15} />
          </button>
        )}
      </div>

      {meta && (
        <div className="mt-2 d-flex align-items-center gap-2 text-success small fw-medium">
          <CheckCircle2 size={15} />
          <span>
            Clarity &amp; Size Validated ({meta.width}×{meta.height} px · {meta.sizeKB} KB)
          </span>
        </div>
      )}

      {error && (
        <div className="mt-2 d-flex align-items-center gap-2 text-danger small fw-medium">
          <AlertCircle size={15} />
          <span>{error}</span>
        </div>
      )}
    </div>
  );
};
