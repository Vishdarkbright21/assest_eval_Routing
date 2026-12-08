import { useEffect, useRef, useState } from "react";
import { MapPin } from "lucide-react";
import { geocodeAddress } from "@/lib/api";
import type { LocationInput } from "@/types/api";

interface AddressInputProps {
  id: string;
  label: string;
  placeholder: string;
  value: LocationInput | null;
  onChange: (loc: LocationInput | null) => void;
  error?: string;
}

export function AddressInput({
  id,
  label,
  placeholder,
  value,
  onChange,
  error,
}: AddressInputProps) {
  const [query, setQuery] = useState(value?.label ?? "");
  const [suggestions, setSuggestions] = useState<LocationInput[]>([]);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    setQuery(value?.label ?? "");
  }, [value?.label]);

  useEffect(() => {
    const trimmed = query.trim();
    if (trimmed.length < 2 || (value && trimmed === value.label)) {
      setSuggestions([]);
      return;
    }

    const timer = setTimeout(async () => {
      abortRef.current?.abort();
      const ctrl = new AbortController();
      abortRef.current = ctrl;
      setLoading(true);
      try {
        const res = await geocodeAddress(trimmed, ctrl.signal);
        setSuggestions(res);
        setOpen(res.length > 0);
      } catch {
        // ignore abort or network errors during typing
      } finally {
        setLoading(false);
      }
    }, 250);

    return () => clearTimeout(timer);
  }, [query, value]);

  return (
    <div className="relative">
      <label htmlFor={id} className="block text-xs font-medium text-slate-700 mb-1">
        {label}
      </label>
      <div className="relative">
        <MapPin className="w-4 h-4 text-slate-400 absolute left-2.5 top-2.5 pointer-events-none" />
        <input
          id={id}
          type="text"
          role="combobox"
          aria-expanded={open}
          aria-autocomplete="list"
          value={query}
          placeholder={placeholder}
          onChange={(e) => {
            setQuery(e.target.value);
            if (value) onChange(null);
          }}
          onFocus={() => suggestions.length > 0 && setOpen(true)}
          onBlur={() => setTimeout(() => setOpen(false), 150)}
          className="w-full pl-8 pr-3 py-2 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        {loading && (
          <span className="absolute right-2.5 top-2.5 text-xs text-slate-400">...</span>
        )}
      </div>
      {open && suggestions.length > 0 && (
        <ul
          role="listbox"
          className="absolute z-30 mt-1 w-full bg-white border border-slate-200 rounded-lg shadow-lg max-h-48 overflow-auto text-sm"
        >
          {suggestions.map((s, idx) => (
            <li
              key={`${s.lat}-${s.lng}-${idx}`}
              role="option"
              aria-selected={false}
              onMouseDown={() => {
                onChange(s);
                setQuery(s.label);
                setOpen(false);
              }}
              className="px-3 py-2 hover:bg-slate-100 cursor-pointer text-slate-800 truncate"
            >
              {s.label}
            </li>
          ))}
        </ul>
      )}
      {error && <p className="text-xs text-red-600 mt-1">{error}</p>}
    </div>
  );
}
