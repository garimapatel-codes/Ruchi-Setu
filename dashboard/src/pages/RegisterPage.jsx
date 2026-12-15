import { useState } from 'react';
import { Link } from 'react-router-dom';
import { API_URL } from '../api';

function RegisterPage() {
  const [form, setForm] = useState({
    name: '',
    email: '',
    phone: '',
    password: '',
    confirmPassword: '',
    business_name: '',
    address: '',
  });
  const [message, setMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const inputClass =
    'w-full mt-2 rounded-lg border border-[#E5DFD3] bg-white px-4 py-3 text-[#173D30] outline-none transition focus:border-[#245C43] focus:ring-2 focus:ring-[#245C43]/10';

  function handleChange(event) {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  }

  async function handleRegister(event) {
    event.preventDefault();
    setMessage('');

    if (form.password !== form.confirmPassword) {
      setMessage('Passwords do not match.');
      return;
    }

    setIsLoading(true);

    try {
      const response = await fetch(`${API_URL}/api/auth/register`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          name: form.name,
          email: form.email,
          phone: form.phone,
          password: form.password,
          business_name: form.business_name,
          address: form.address,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        setMessage(
          typeof data.detail === 'string'
            ? data.detail
            : 'Registration failed. Please check your details.'
        );
        return;
      }

      setMessage('Account created successfully! You can now log in.');
    } catch {
      setMessage('Could not connect to the backend. Make sure it is running.');
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#FFF8E9] px-6 py-12">
      <div className="mx-auto max-w-2xl">
        <Link to="/" className="text-2xl font-bold text-[#173D30]">
          Ruchi<span className="text-[#D96B32]">-Setu</span>
        </Link>

        <div className="mt-10 rounded-2xl border border-[#EAE4D8] bg-white p-7 shadow-sm md:p-10">
          <p className="text-sm font-bold tracking-widest text-[#D96B32]">
            JOIN RUCHI-SETU
          </p>

          <h1 className="mt-3 text-3xl font-bold text-[#173D30]">
            Create your seller account
          </h1>

          <p className="mt-3 text-gray-600">
            Set up your account and tell us a little about your food business.
          </p>

          <form onSubmit={handleRegister} className="mt-8 space-y-8">
            <section>
              <h2 className="text-lg font-bold text-[#173D30]">
                Account Details
              </h2>

              <div className="mt-5 space-y-5">
                <div>
                  <label htmlFor="name" className="font-medium text-sm">
                    Full Name
                  </label>
                  <input
                    id="name"
                    name="name"
                    type="text"
                    placeholder="Enter your full name"
                    className={inputClass}
                    value={form.name}
                    onChange={handleChange}
                    required
                  />
                </div>

                <div>
                  <label htmlFor="email" className="font-medium text-sm">
                    Email Address
                  </label>
                  <input
                    id="email"
                    name="email"
                    type="email"
                    placeholder="you@example.com"
                    className={inputClass}
                    value={form.email}
                    onChange={handleChange}
                    required
                  />
                </div>

                <div>
                  <label htmlFor="phone" className="font-medium text-sm">
                    Phone Number
                  </label>
                  <input
                    id="phone"
                    name="phone"
                    type="tel"
                    placeholder="Enter your phone number"
                    className={inputClass}
                    value={form.phone}
                    onChange={handleChange}
                    required
                  />
                </div>

                <div>
                  <label htmlFor="password" className="font-medium text-sm">
                    Password
                  </label>
                  <input
                    id="password"
                    name="password"
                    type="password"
                    placeholder="Create a password"
                    className={inputClass}
                    value={form.password}
                    onChange={handleChange}
                    minLength={8}
                    required
                  />
                </div>

                <div>
                  <label
                    htmlFor="confirmPassword"
                    className="font-medium text-sm"
                  >
                    Confirm Password
                  </label>
                  <input
                    id="confirmPassword"
                    name="confirmPassword"
                    type="password"
                    placeholder="Re-enter your password"
                    className={inputClass}
                    value={form.confirmPassword}
                    onChange={handleChange}
                    minLength={8}
                    required
                  />
                </div>
              </div>
            </section>

            <div className="border-t border-gray-100" />

            <section>
              <h2 className="text-lg font-bold text-[#173D30]">
                Business Details
              </h2>

              <div className="mt-5 space-y-5">
                <div>
                  <label
                    htmlFor="business_name"
                    className="font-medium text-sm"
                  >
                    Business Name
                  </label>
                  <input
                    id="business_name"
                    name="business_name"
                    type="text"
                    placeholder="Enter your business name"
                    className={inputClass}
                    value={form.business_name}
                    onChange={handleChange}
                    required
                  />
                </div>

                <div>
                  <label htmlFor="address" className="font-medium text-sm">
                    Business Address
                  </label>
                  <textarea
                    id="address"
                    name="address"
                    rows="3"
                    placeholder="Enter your business address"
                    className={inputClass}
                    value={form.address}
                    onChange={handleChange}
                    required
                  />
                </div>
              </div>
            </section>

            <button
              type="submit"
              disabled={isLoading}
              className="w-full rounded-lg bg-[#173D30] px-6 py-3.5 font-semibold text-white transition hover:bg-[#245C43] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isLoading ? 'Creating account…' : 'Create Account'}
            </button>

            {message && (
              <p role="status" className="text-sm text-[#245C43]">
                {message}
              </p>
            )}

            <p className="text-center text-sm text-gray-600">
              Already have an account?{' '}
              <Link
                to="/login"
                className="font-semibold text-[#245C43] hover:underline"
              >
                Login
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

export default RegisterPage;