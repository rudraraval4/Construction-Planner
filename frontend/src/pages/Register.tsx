import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { register as registerUser } from "@/api/auth";
import { useAuthStore } from "@/stores/authStore";
import { getApiErrorMessage } from "@/lib/errors";
import { toast } from "@/stores/toastStore";

const schema = z.object({
  name: z.string().min(1, "Name is required"),
  email: z.string().email("Enter a valid email"),
  password: z.string().min(8, "Password must be at least 8 characters"),
  organization: z.string().optional(),
  phone: z.string().optional(),
});

type FormValues = z.infer<typeof schema>;

const FIELDS = [
  { k: "name", label: "Full name", type: "text" },
  { k: "email", label: "Email", type: "email" },
  { k: "password", label: "Password (min 8 chars)", type: "password" },
  { k: "organization", label: "Organization (optional)", type: "text" },
  { k: "phone", label: "Phone (optional)", type: "tel" },
] as const;

export default function Register() {
  const navigate = useNavigate();
  const setAuth = useAuthStore((s) => s.setAuth);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({ resolver: zodResolver(schema) });

  async function onSubmit(values: FormValues) {
    try {
      const user = await registerUser({
        name: values.name,
        email: values.email,
        password: values.password,
        organization: values.organization || undefined,
        phone: values.phone || undefined,
      });
      setAuth(user);
      toast.success("Account created");
      navigate("/");
    } catch (err: unknown) {
      setError("root", { message: getApiErrorMessage(err, "Registration failed") });
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-4 py-8">
      <form
        onSubmit={handleSubmit(onSubmit)}
        noValidate
        className="w-full max-w-md space-y-4 rounded-2xl border border-slate-200 bg-white p-8 shadow-sm"
      >
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Create account</h1>
          <p className="mt-1 text-sm text-slate-500">Start planning your projects</p>
        </div>

        {errors.root && (
          <div className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
            {errors.root.message}
          </div>
        )}

        {FIELDS.map(({ k, label, type }) => (
          <div key={k}>
            <label className="text-sm font-medium text-slate-700">{label}</label>
            <input
              type={type}
              {...register(k)}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
            />
            {errors[k] && <p className="mt-1 text-xs text-red-600">{errors[k]?.message}</p>}
          </div>
        ))}

        <button
          type="submit"
          disabled={isSubmitting}
          className="w-full rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
        >
          {isSubmitting ? "Creating…" : "Create account"}
        </button>

        <p className="text-center text-sm text-slate-600">
          Already have an account?{" "}
          <Link to="/login" className="font-medium text-brand-600 hover:underline">
            Sign in
          </Link>
        </p>
      </form>
    </div>
  );
}
