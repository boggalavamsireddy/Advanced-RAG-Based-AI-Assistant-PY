import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Compass, ArrowRight } from 'lucide-react';
import { api, ApiError } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { AlertBanner } from '../components/ui';

const registerSchema = z.object({
  full_name: z.string().min(2, 'Full name must be at least 2 characters.'),
  email: z.string().email('Enter a valid email address.'),
  password: z
    .string()
    .min(8, 'Password must be at least 8 characters.')
    .refine(
      (val) => /[a-zA-Z]/.test(val) && /\d/.test(val),
      'Password must include at least one letter and one number.'
    ),
  target_role: z.string().optional(),
  location: z.string().optional(),
});

type RegisterForm = z.infer<typeof registerSchema>;

export function RegisterPage() {
  const { setSession } = useAuth();
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterForm>({ resolver: zodResolver(registerSchema) });

  const onSubmit = async (values: RegisterForm) => {
    setServerError(null);
    try {
      const res = await api.register(values);
      setSession(res.access_token, res.user);
      navigate('/dashboard');
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : 'Unable to register account.');
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col justify-center items-center px-4 py-10">
      <div className="w-full max-w-md">
        <Link to="/" className="flex items-center justify-center gap-2.5 mb-8">
          <div className="h-9 w-9 rounded-lg bg-slate-900 text-white flex items-center justify-center">
            <Compass className="h-5 w-5" />
          </div>
          <span className="font-display font-bold text-xl text-slate-900">NEXUS AI</span>
        </Link>

        <div className="nexus-card p-7">
          <h1 className="text-xl font-bold text-slate-900">Create your NEXUS AI account</h1>
          <p className="text-sm text-slate-600 mt-1">
            Private, user-isolated career intelligence workspace.
          </p>

          {serverError && (
            <div className="mt-4">
              <AlertBanner type="error" message={serverError} />
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4" noValidate>
            <div>
              <label htmlFor="full_name" className="block text-sm font-medium text-slate-700 mb-1">
                Full name
              </label>
              <input
                id="full_name"
                type="text"
                className="nexus-input"
                placeholder="Alex Morgan"
                {...register('full_name')}
              />
              {errors.full_name && (
                <p className="text-xs text-red-600 mt-1">{errors.full_name.message}</p>
              )}
            </div>

            <div>
              <label htmlFor="email" className="block text-sm font-medium text-slate-700 mb-1">
                Email address
              </label>
              <input
                id="email"
                type="email"
                className="nexus-input"
                placeholder="alex@example.com"
                {...register('email')}
              />
              {errors.email && <p className="text-xs text-red-600 mt-1">{errors.email.message}</p>}
            </div>

            <div>
              <label htmlFor="password" className="block text-sm font-medium text-slate-700 mb-1">
                Password
              </label>
              <input
                id="password"
                type="password"
                className="nexus-input"
                placeholder="Minimum 8 chars with letters & numbers"
                {...register('password')}
              />
              {errors.password && (
                <p className="text-xs text-red-600 mt-1">{errors.password.message}</p>
              )}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label htmlFor="target_role" className="block text-sm font-medium text-slate-700 mb-1">
                  Target role (optional)
                </label>
                <input
                  id="target_role"
                  type="text"
                  className="nexus-input"
                  placeholder="Backend Engineer"
                  {...register('target_role')}
                />
              </div>
              <div>
                <label htmlFor="location" className="block text-sm font-medium text-slate-700 mb-1">
                  Location (optional)
                </label>
                <input
                  id="location"
                  type="text"
                  className="nexus-input"
                  placeholder="Remote / Austin, TX"
                  {...register('location')}
                />
              </div>
            </div>

            <button type="submit" disabled={isSubmitting} className="nexus-btn-primary w-full py-2.5">
              {isSubmitting ? 'Creating account...' : 'Create workspace'}
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          <p className="text-sm text-slate-600 text-center mt-6">
            Already have an account?{' '}
            <Link to="/login" className="font-semibold text-blue-600 hover:text-blue-700">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
