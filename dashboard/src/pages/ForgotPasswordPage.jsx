
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { API_URL } from '../api';

function ForgotPasswordPage() {
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  const inputClass =
    'w-full mt-2 rounded-lg border border-[#E5DFD3] bg-white px-4 py-3 text-[#173D30] outline-none transition focus:border-[#245C43] focus:ring-2 focus:ring-[#245C43]/10';

  async function handleSubmit(event) {
    event.preventDefault();
    setMessage('');
    setIsLoading(true);

    try {
      const response = await fetch(`${API_URL}/api/auth/forgot-password`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email.trim() }),
      });
      if (!response.ok) throw new Error('failed');
      setSubmitted(true);
    } catch {
      setMessage('Something went wrong. Please try again.');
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
          {!submitted ? (
            <>
              <p className="text-sm font-bold tracking-widest text-[#D96B32]">
                ACCOUNT RECOVERY
              </p>

              <h1 className="mt-3 text-3xl font-bold text-[#173D30]">
                Forgot your password?
              </h1>

              <p className="mt-3 text-gray-600">
                Enter the email address associated with your account. We'll
                send you instructions to reset your password.
              </p>

              <form onSubmit={handleSubmit} className="mt-8 space-y-5">
                <div>
                  <label htmlFor="email" className="text-sm font-medium">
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

                <button
                  type="submit"
                  disabled={isLoading}
                  className="w-full rounded-lg bg-[#173D30] px-6 py-3.5 font-semibold text-white transition hover:bg-[#245C43] disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {isLoading ? 'Sending…' : 'Send Reset Instructions'}
                </button>

                {message && (
                  <p role="alert" className="text-sm text-red-600">
                    {message}
                  </p>
                )}
              </form>
            </>
          ) : (
            <div className="text-center">
              <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-green-100 text-2xl text-[#245C43]">
                ✓
              </div>

              <h1 className="mt-5 text-2xl font-bold text-[#173D30]">
                Check your email
              </h1>

              <p className="mt-3 text-gray-600">
                If an account exists for <strong>{email}</strong>, password
                reset instructions will be sent to that address.
              </p>

              <button
                type="button"
                onClick={() => {
                  setSubmitted(false);
                  setEmail('');
                }}
                className="mt-6 text-sm font-semibold text-[#245C43] hover:underline"
              >
                Try another email
              </button>
            </div>
          )}

          <div className="mt-8 border-t border-[#EAE4D8] pt-6 text-center">
            <Link
              to="/login"
              className="text-sm font-semibold text-[#245C43] hover:underline"
            >
              ← Back to Login
            </Link>
          </div>
        </div>

        <p className="mt-6 text-center text-xs text-gray-500">
          © {new Date().getFullYear()} Ruchi-Setu
        </p>
      </div>
    </div>
  );
}

export default ForgotPasswordPage;
