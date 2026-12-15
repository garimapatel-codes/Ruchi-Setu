
import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { API_URL } from '../api';

function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token') || '';
  const [isSaving, setIsSaving] = useState(false);
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [error, setError] = useState('');
  const [isUpdated, setIsUpdated] = useState(false);

  const inputClass =
    'w-full mt-2 rounded-lg border border-[#E5DFD3] bg-white px-4 py-3 text-[#173D30] outline-none transition focus:border-[#245C43] focus:ring-2 focus:ring-[#245C43]/10';

  async function handleSubmit(event) {
    event.preventDefault();
    setError('');

    if (!token) {
      setError('This page needs the reset link from your WhatsApp. Please request a new link.');
      return;
    }

    if (password.length < 8) {
      setError('Password must be at least 8 characters long.');
      return;
    }

    if (password !== confirmPassword) {
      setError('Passwords do not match. Please try again.');
      return;
    }

    setIsSaving(true);
    try {
      const response = await fetch(`${API_URL}/api/auth/reset-password`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ token, password }),
      });
      const data = await response.json().catch(() => null);
      if (!response.ok) {
        setError(
          typeof data?.detail === 'string'
            ? data.detail
            : 'Could not change the password. Please request a new link.'
        );
        return;
      }
      setIsUpdated(true);
    } catch {
      setError('Could not connect to the server. Please try again.');
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#FFF8E9] px-6 py-12">
      <div className="mx-auto max-w-md">
        <Link to="/" className="text-2xl font-bold text-[#173D30]">
          Ruchi<span className="text-[#D96B32]">-Setu</span>
        </Link>

        <div className="mt-10 rounded-2xl border border-[#EAE4D8] bg-white p-7 shadow-sm md:p-10">
          {!isUpdated ? (
            <>
              <p className="text-sm font-bold tracking-widest text-[#D96B32]">
                ACCOUNT RECOVERY
              </p>

              <h1 className="mt-3 text-3xl font-bold text-[#173D30]">
                Create a new password
              </h1>

              <p className="mt-3 text-gray-600">
                Choose a new password for your Ruchi-Setu account.
              </p>

              <form onSubmit={handleSubmit} className="mt-8 space-y-5">
                <div>
                  <label htmlFor="password" className="text-sm font-medium">
                    New Password
                  </label>

                  <div className="relative">
                    <input
                      id="password"
                      type={showPassword ? 'text' : 'password'}
                      autoComplete="new-password"
                      placeholder="Enter new password"
                      className={inputClass}
                      value={password}
                      onChange={(event) => setPassword(event.target.value)}
                      required
                    />

                    <button
                      type="button"
                      onClick={() => setShowPassword(!showPassword)}
                      className="absolute right-3 top-1/2 mt-1 -translate-y-1/2 text-sm font-semibold text-[#245C43]"
                    >
                      {showPassword ? 'Hide' : 'Show'}
                    </button>
                  </div>

                  <p className="mt-2 text-xs text-gray-500">
                    Use at least 8 characters.
                  </p>
                </div>

                <div>
                  <label
                    htmlFor="confirmPassword"
                    className="text-sm font-medium"
                  >
                    Confirm New Password
                  </label>

                  <div className="relative">
                    <input
                      id="confirmPassword"
                      type={showConfirmPassword ? 'text' : 'password'}
                      autoComplete="new-password"
                      placeholder="Re-enter new password"
                      className={inputClass}
                      value={confirmPassword}
                      onChange={(event) =>
                        setConfirmPassword(event.target.value)
                      }
                      required
                    />

                    <button
                      type="button"
                      onClick={() =>
                        setShowConfirmPassword(!showConfirmPassword)
                      }
                      className="absolute right-3 top-1/2 mt-1 -translate-y-1/2 text-sm font-semibold text-[#245C43]"
                    >
                      {showConfirmPassword ? 'Hide' : 'Show'}
                    </button>
                  </div>
                </div>

                {error && (
                  <p role="alert" className="text-sm text-red-600">
                    {error}
                  </p>
                )}

                <button
                  type="submit"
                  disabled={isSaving}
                  className="w-full rounded-lg bg-[#173D30] px-6 py-3.5 font-semibold text-white transition hover:bg-[#245C43] disabled:bg-gray-400"
                >
                  {isSaving ? 'Updating...' : 'Update Password'}
                </button>
              </form>
            </>
          ) : (
            <div className="text-center">
              <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-green-100 text-2xl text-[#245C43]">
                ✓
              </div>

              <h1 className="mt-5 text-2xl font-bold text-[#173D30]">
                Password updated!
              </h1>

              <p className="mt-3 text-gray-600">
                Your new password has passed the frontend checks. Backend
                integration is still required to actually update your account.
              </p>

              <Link
                to="/login"
                className="mt-6 inline-block rounded-lg bg-[#173D30] px-6 py-3 font-semibold text-white hover:bg-[#245C43]"
              >
                Back to Login
              </Link>
            </div>
          )}

          {!isUpdated && (
            <div className="mt-8 border-t border-[#EAE4D8] pt-6 text-center">
              <Link
                to="/login"
                className="text-sm font-semibold text-[#245C43] hover:underline"
              >
                ← Back to Login
              </Link>
            </div>
          )}
        </div>

        <p className="mt-6 text-center text-xs text-gray-500">
          © {new Date().getFullYear()} Ruchi-Setu
        </p>
      </div>
    </div>
  );
}

export default ResetPasswordPage;
