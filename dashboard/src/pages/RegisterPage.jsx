
import { Link } from 'react-router-dom';

function RegisterPage() {
  const inputClass =
    'w-full mt-2 rounded-lg border border-[#E5DFD3] bg-white px-4 py-3 text-[#173D30] outline-none transition focus:border-[#245C43] focus:ring-2 focus:ring-[#245C43]/10';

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

          <form className="mt-8 space-y-8">

            {/* Account Details */}
            <section>
              <h2 className="text-lg font-bold text-[#173D30]">
                Account Details
              </h2>

              <div className="mt-5 space-y-5">

                <div>
                  <label className="font-medium text-sm">Full Name</label>
                  <input
                    type="text"
                    placeholder="Enter your full name"
                    className={inputClass}
                    required
                  />
                </div>

                <div>
                  <label className="font-medium text-sm">Email Address</label>
                  <input
                    type="email"
                    placeholder="you@example.com"
                    className={inputClass}
                    required
                  />
                </div>

                <div>
                  <label className="font-medium text-sm">Phone Number</label>
                  <input
                    type="tel"
                    placeholder="Enter your phone number"
                    className={inputClass}
                    required
                  />
                </div>

                <div>
                  <label className="font-medium text-sm">Password</label>
                  <input
                    type="password"
                    placeholder="Create a password"
                    className={inputClass}
                    required
                  />
                </div>

                <div>
                  <label className="font-medium text-sm">Confirm Password</label>
                  <input
                    type="password"
                    placeholder="Re-enter your password"
                    className={inputClass}
                    required
                  />
                </div>

              </div>
            </section>

            <div className="border-t border-gray-100"></div>

            {/* Business Details */}
            <section>
              <h2 className="text-lg font-bold text-[#173D30]">
                Business Details
              </h2>

              <div className="mt-5 space-y-5">

                <div>
                  <label className="font-medium text-sm">Business Name</label>
                  <input
                    type="text"
                    placeholder="Enter your business name"
                    className={inputClass}
                    required
                  />
                </div>

                <div>
                  <label className="font-medium text-sm">Business Address</label>
                  <textarea
                    rows="3"
                    placeholder="Enter your business address"
                    className={inputClass}
                    required
                  ></textarea>
                </div>

              </div>
            </section>

            <button
              type="button"
              className="w-full rounded-lg bg-[#173D30] px-6 py-3.5 font-semibold text-white transition hover:bg-[#245C43]"
            >
              Create Account
            </button>

            <p className="text-center text-sm text-gray-600">
              Already have an account?{' '}
              <Link to="/login" className="font-semibold text-[#245C43] hover:underline">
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
