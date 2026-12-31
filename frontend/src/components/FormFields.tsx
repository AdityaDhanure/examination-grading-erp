import { useId } from "react";

import type {
  InputHTMLAttributes,
  SelectHTMLAttributes,
} from "react";

interface InputProps
  extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
}

export function InputField({
  label,
  id,
  ...props
}: InputProps) {
  const generatedId = useId();
  const fieldId = id || generatedId;

  return (
    <div className="form-group">
      <label htmlFor={fieldId}>{label}</label>
      <input id={fieldId} {...props} />
    </div>
  );
}

interface SelectProps
  extends SelectHTMLAttributes<HTMLSelectElement> {
  label: string;
  options: {
    value: string | number;
    label: string;
  }[];
}

export function SelectField({
  label,
  options,
  id,
  ...props
}: SelectProps) {
  const generatedId = useId();
  const fieldId = id || generatedId;

  return (
    <div className="form-group">
      <label htmlFor={fieldId}>{label}</label>

      <select id={fieldId} {...props}>
        <option value="">Select {label.toLowerCase()}</option>

        {options.map((option) => (
          <option
            key={option.value}
            value={option.value}
          >
            {option.label}
          </option>
        ))}
      </select>
    </div>
  );
}