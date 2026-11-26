import { useId } from "react";

interface Choice<Value> {
  value: Value;
  label: string;
  description?: string;
}

export function Choices<Value extends string>({
  title,
  selected,
  options,
  onChange,
}: {
  title: string;
  selected: Value;
  options: Choice<Value>[];
  onChange: (value: Value) => void;
}) {
  const group = useId();
  return (
    <fieldset className="choices">
      <legend>{title}</legend>
      {options.map((option) => (
        <label key={option.value} className="choice">
          <input
            type="radio"
            name={group}
            value={option.value}
            checked={selected === option.value}
            onChange={() => onChange(option.value)}
          />
          <span>
            <span className="choice-title">{option.label}</span>
            {option.description && (
              <span className="field-help">{option.description}</span>
            )}
          </span>
        </label>
      ))}
    </fieldset>
  );
}
