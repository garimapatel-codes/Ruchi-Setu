
import { Link } from 'react-router-dom';

function LoginPage() {
  const inputClass =
    'w-full mt-2 rounded-lg border border-[#E5DFD3] bg-white px-4 py-3 text-[#173D30] outline-none transition focus:border-[#245C43] focus:ring-2 focus:ring-[#245C43]/10';

  return (
    <div className="min-h-screen bg-[#FFF8E9] px-6 py-12">
      <div className="mx-auto max-w-md">

        {/* Logo */}
        <Link to="/" className="text-2xl font-bold text-[#173D30]">
          Ruchi<span className="text-[#D96B32]">-Setu</span>
        </Link>

        {/* Login Card */}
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

          <form className="mt-8 space-y-5">

            {/* Email */}
            <div>
              <label className="font-medium text-sm">
                Email Address
              </label>

              <input
                type="email"
                placeholder="you@example.com"
                className={inputClass}
                required
              />
            </div>

            {/* Password */}
            <div>
              <label className="font-medium text-sm">
                Password
              </label>

              <input
                type="password"
                placeholder="Enter your password"
                className={inputClass}
                required
              />
            </div>

            {/* Forgot Password */}
            <div className="flex justify-end">
              <Link
                to="/forgot-password"
                className="text-sm font-semibold text-[#245C43] hover:underline"
              >
                Forgot Password?
              </Link>
            </div>

            {/* Login Button */}
            <button
              type="button"
              className="w-full rounded-lg bg-[#173D30] px-6 py-3.5 font-semibold text-white transition hover:bg-[#245C43]"
            >
              Login
            </button>

            {/* Register Link */}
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

        {/* Footer */}
        <p className="mt-6 text-center text-xs text-gray-500">
          © {new Date().getFullYear()} Ruchi-Setu
        </p>

      </div>
    </div>
  );
}

export default LoginPage;
