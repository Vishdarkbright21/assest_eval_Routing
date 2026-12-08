import { zodResolver } from "@hookform/resolvers/zod";
import { Controller, useForm } from "react-hook-form";
import { z } from "zod";
import { AddressInput } from "@/components/AddressInput";
import { EXAMPLE_TRIPS, QUICK_WEIGHTS } from "@/lib/constants";
import { nextFullHourLocalInputValue } from "@/lib/formatters";
import type { AnalyzeRequest, LocationInput } from "@/types/api";

const LocationSchema = z.object({
  lat: z.number(),
  lng: z.number(),
  label: z.string().min(1),
});

const TripSchema = z
  .object({
    origin: LocationSchema.nullable().refine((v) => v !== null, "Pick an origin from the list"),
    destination: LocationSchema.nullable().refine(
      (v) => v !== null,
      "Pick a destination from the list"
    ),
    departureLocal: z.string().min(1, "Departure time is required"),
    loadWeightLb: z.coerce
      .number()
      .int()
      .min(1, "Weight must be at least 1 lb")
      .max(80_000, "Max legal gross weight is 80,000 lb"),
    intervalMiles: z.enum(["auto", "10", "25", "50"]),
  })
  .refine(
    (v) =>
      !v.origin ||
      !v.destination ||
      v.origin.label !== v.destination.label,
    { message: "Origin and destination must differ", path: ["destination"] }
  );

type TripFormValues = z.infer<typeof TripSchema>;

interface TripFormProps {
  onSubmit: (payload: AnalyzeRequest) => void;
  isLoading: boolean;
}

export function TripForm({ onSubmit, isLoading }: TripFormProps) {
  const {
    control,
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<TripFormValues>({
    resolver: zodResolver(TripSchema),
    defaultValues: {
      origin: null,
      destination: null,
      departureLocal: nextFullHourLocalInputValue(),
      loadWeightLb: 42000,
      intervalMiles: "auto",
    },
  });

  const applyExample = (ex: (typeof EXAMPLE_TRIPS)[number]) => {
    setValue("origin", ex.origin as LocationInput, { shouldValidate: true });
    setValue("destination", ex.destination as LocationInput, { shouldValidate: true });
    setValue("loadWeightLb", ex.weight, { shouldValidate: true });
  };

  const submitHandler = (values: TripFormValues) => {
    if (!values.origin || !values.destination) return;
    const iso = new Date(values.departureLocal).toISOString();
    onSubmit({
      origin: values.origin,
      destination: values.destination,
      departure_time: iso,
      load_weight_lb: values.loadWeightLb,
      interval_miles: values.intervalMiles,
    });
  };

  return (
    <form onSubmit={handleSubmit(submitHandler)} className="space-y-3">
      <div className="flex flex-wrap gap-1.5">
        {EXAMPLE_TRIPS.map((ex) => (
          <button
            key={ex.label}
            type="button"
            onClick={() => applyExample(ex)}
            className="text-[11px] px-2 py-1 rounded-md bg-slate-100 hover:bg-slate-200 text-slate-700 font-medium transition"
          >
            {ex.label}
          </button>
        ))}
      </div>

      <Controller
        name="origin"
        control={control}
        render={({ field }) => (
          <AddressInput
            id="origin-input"
            label="Origin"
            placeholder="e.g. Denver, CO"
            value={field.value}
            onChange={field.onChange}
            error={errors.origin?.message}
          />
        )}
      />

      <Controller
        name="destination"
        control={control}
        render={({ field }) => (
          <AddressInput
            id="destination-input"
            label="Destination"
            placeholder="e.g. Chicago, IL"
            value={field.value}
            onChange={field.onChange}
            error={errors.destination?.message}
          />
        )}
      />

      <div>
        <label htmlFor="departure-input" className="block text-xs font-medium text-slate-700 mb-1">
          Departure Time
        </label>
        <input
          id="departure-input"
          type="datetime-local"
          {...register("departureLocal")}
          className="w-full px-3 py-2 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        {errors.departureLocal && (
          <p className="text-xs text-red-600 mt-1">{errors.departureLocal.message}</p>
        )}
      </div>

      <div>
        <label htmlFor="weight-input" className="block text-xs font-medium text-slate-700 mb-1">
          Load Weight (lb)
        </label>
        <input
          id="weight-input"
          type="number"
          min={1}
          max={80000}
          {...register("loadWeightLb")}
          className="w-full px-3 py-2 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <div className="flex gap-1.5 mt-1.5">
          {QUICK_WEIGHTS.map((w) => (
            <button
              key={w}
              type="button"
              onClick={() => setValue("loadWeightLb", w, { shouldValidate: true })}
              className="text-[11px] px-2 py-0.5 rounded bg-slate-100 hover:bg-slate-200 text-slate-700"
            >
              {w / 1000}k
            </button>
          ))}
        </div>
        {errors.loadWeightLb && (
          <p className="text-xs text-red-600 mt-1">{errors.loadWeightLb.message}</p>
        )}
      </div>

      <div>
        <label htmlFor="interval-select" className="block text-xs font-medium text-slate-700 mb-1">
          Checkpoint Interval
        </label>
        <select
          id="interval-select"
          {...register("intervalMiles")}
          className="w-full px-3 py-2 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="auto">Auto (10 / 25 / 50 mi)</option>
          <option value="10">Every 10 miles</option>
          <option value="25">Every 25 miles</option>
          <option value="50">Every 50 miles</option>
        </select>
      </div>

      <button
        type="submit"
        disabled={isLoading}
        className="w-full py-2.5 px-4 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white text-sm font-semibold rounded-lg transition cursor-pointer"
      >
        {isLoading ? "Analyzing routes..." : "Analyze routes"}
      </button>
    </form>
  );
}
