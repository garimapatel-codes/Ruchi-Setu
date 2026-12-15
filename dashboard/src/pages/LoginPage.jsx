
import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { API_URL } from '../api';

function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [message, setMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const inputClass =
    'w-full mt-2 rounded-lg border border-[#E5DFD3] bg-white px-4 py-3 text-[#173D30] outline-none transition focus:border-[#245C43] focus:ring-2 focus:ring-[#245C43]/10';

  async function handleLogin(event) {
    event.preventDefault();
    setMessage('');
    setIsLoading(true);

    try {
      const response = await fetch(`${API_URL}/api/auth/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email, password }),
      });

      const data = await response.json();

      if (!response.ok) {
        setMessage(
          typeof data.detail === 'string'
            ? data.detail
            : 'Login failed. Please check your email and password.'
        );
        return;
      }

      // Save the login token
      localStorage.setItem('access_token', data.access_token);

      // Go back to the page that asked for a login, else the dashboard
      const from = location.state?.from;
      navigate(typeof from === 'string' && (from.startsWith('/seller') || from.startsWith('/batch/')) ? from : '/seller', { replace: true });
    } catch {
      setMessage('Could not connect to the backend. Make sure it is running.');
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#FFF8E9] px-6 py-12">
      <div className="mx-auto max-w-md">
        <Link to="/" className="text-2xl font-bold text-[#173D30]">
          Ruchi<span className="text-[#D96B32]">-Setu</span>
        </Link>

        <div className="mt-10 rounded-2xl border border-[#EAE4D8] bg-white p-7 shadow-sm md:p-10">
          <p className="text-sm font-bold tracking-widest text-[#D96B32]">
            WELCOME BACK
          </p>

          <h1 className="mt-3 text-3xl font-bold text-[#173D30]">
            Login to your account
          </h1>

          <p className="mt-3 text-gray-600">
            Manage your food business with Ruchi-Setu.
          </p>

          <form onSubmit={handleLogin} className="mt-8 space-y-5">
            <div>
              <label htmlFor="email" className="font-medium text-sm">
                Email Address
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                placeholder="you@example.com"
                className={inputClass}
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
              />
            </div>

            <div>
              <label htmlFor="password" className="font-medium text-sm">
                Password
              </label>
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                placeholder="Enter your password"
                className={inputClass}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
            </div>

            {/* Forgot Password Link */}
            <div className="flex justify-end">
              <Link
                to="/forgot-password"
                className="text-sm font-semibold text-[#245C43] hover:underline"
              >
                Forgot Password?
              </Link>
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="w-full rounded-lg bg-[#173D30] px-6 py-3.5 font-semibold text-white transition hover:bg-[#245C43] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isLoading ? 'Logging in…' : 'Login'}
            </button>

            {message && (
              <p role="status" className="text-sm text-[#245C43]">
                {message}
              </p>
            )}

            <p className="pt-3 text-center text-sm text-gray-600">
              Don't have an account?{' '}
              <Link
                to="/register"
                className="font-semibold text-[#245C43] hover:underline"
              >
                Create Account
              </Link>
            </p>
          </form>
        </div>

        <p className="mt-6 text-center text-xs text-gray-500">
          © {new Date().getFullYear()} Ruchi-Setu
        </p>
      </div>
    </div>
  );
}

export default LoginPage;
