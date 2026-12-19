import React, { useEffect, useState } from "react";

export interface CountryDialCode {
  code: string;
  label: string;
}

export const COUNTRY_DIAL_CODES: CountryDialCode[] = [
  { code: "+91", label: "IN +91" },
  { code: "+1", label: "US/CA +1" },
  { code: "+44", label: "UK +44" },
  { code: "+971", label: "UAE +971" },
  { code: "+65", label: "SG +65" },
  { code: "+61", label: "AU +61" },
  { code: "+49", label: "DE +49" },
  { code: "+33", label: "FR +33" },
  { code: "+81", label: "JP +81" },
  { code: "+86", label: "CN +86" },
  { code: "+966", label: "SA +966" },
  { code: "+974", label: "QA +974" },
  { code: "+60", label: "MY +60" },
  { code: "+41", label: "CH +41" },
  { code: "+31", label: "NL +31" },
  { code: "+353", label: "IE +353" },
  { code: "+64", label: "NZ +64" },
  { code: "+27", label: "ZA +27" },
];

const SORTED_CODES = [...COUNTRY_DIAL_CODES].sort((a, b) => b.code.length - a.code.length);

function splitPhoneValue(raw: string): { dialCode: string; localNumber: string } {
  const trimmed = (raw || "").trim();
  if (!trimmed) return { dialCode: "+91", localNumber: "" };
  for (const item of SORTED_CODES) {
    if (trimmed.startsWith(item.code)) {
      return {
        dialCode: item.code,
        localNumber: trimmed.slice(item.code.length).replace(/^[\s-]+/, ""),
      };
    }
  }
  const generic = trimmed.match(/^(\+\d{1,4})[\s-]*(.*)$/);
  if (generic) {
    return { dialCode: generic[1], localNumber: generic[2] };
  }
  return { dialCode: "+91", localNumber: trimmed };
}

interface PhoneInputProps {
  value: string;
  onChange: (value: string) => void;
  size?: "sm" | "md";
  placeholder?: string;
  required?: boolean;
  disabled?: boolean;
}

export const PhoneInput: React.FC<PhoneInputProps> = ({
  value,
  onChange,
  size = "md",
  placeholder = "98765 43210",
  required = false,
  disabled = false,
}) => {
  const parsed = splitPhoneValue(value);
  const [dialCode, setDialCode] = useState<string>(parsed.dialCode);

  useEffect(() => {
    const next = splitPhoneValue(value);
    if (value && next.dialCode !== dialCode) {
      setDialCode(next.dialCode);
    }
  }, [value]);

  const emit = (code: string, local: string) => {
    const cleaned = local.replace(/[^\d\s-]/g, "");
    if (!cleaned.trim()) {
      onChange("");
      return;
    }
    onChange(`${code} ${cleaned.trimStart()}`);
  };

  const hasKnownCode = COUNTRY_DIAL_CODES.some((c) => c.code === dialCode);

  return (
    <div className={`input-group ${size === "sm" ? "input-group-sm" : ""}`}>
      <select
        className="form-select flex-grow-0"
        style={{ width: size === "sm" ? 102 : 112 }}
        aria-label="Country Code"
        value={dialCode}
        disabled={disabled}
        onChange={(e) => {
          const nextCode = e.target.value;
          setDialCode(nextCode);
          if (parsed.localNumber) {
            emit(nextCode, parsed.localNumber);
          }
        }}
      >
        {!hasKnownCode && <option value={dialCode}>{dialCode}</option>}
        {COUNTRY_DIAL_CODES.map((c) => (
          <option key={c.code} value={c.code}>
            {c.label}
          </option>
        ))}
      </select>
      <input
        type="tel"
        className="form-control"
        placeholder={placeholder}
        value={parsed.localNumber}
        required={required}
        disabled={disabled}
        onChange={(e) => emit(dialCode, e.target.value)}
      />
    </div>
  );
};
