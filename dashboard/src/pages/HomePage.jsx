
import { Link } from 'react-router-dom';

const features = [
  {
    number: '01',
    title: 'Product Management',
    description:
      'Add and manage your food products, product details and essential information.',
  },
  {
    number: '02',
    title: 'Stock Management',
    description:
      'Track your inventory and batches so you know what stock is available.',
  },
  {
    number: '03',
    title: 'Order Management',
    description:
      'Keep your orders organised and manage them from one place.',
  },
  {
    number: '04',
    title: 'Batch Traceability',
    description:
      'Make product batch information accessible through batch lookup.',
  },
];

function HomePage() {
  return (
    <div className="min-h-screen bg-[#F4EFE4] text-gray-800">

      {/* Navigation */}
      <nav className="flex items-center justify-between px-6 md:px-16 py-5 bg-white">
        <Link to="/" className="text-2xl font-bold text-[#245C43]">
          Ruchi-Setu
        </Link>

        <div className="flex items-center gap-5">
          <Link to="/login" className="font-medium hover:text-[#245C43]">
            Login
          </Link>

          <Link
            to="/register"
            className="bg-[#245C43] text-white px-5 py-2.5 rounded-lg hover:bg-green-800 transition"
          >
            Register
          </Link>
        </div>
      </nav>

      
{/* Hero Section */}
<section className="px-6 md:px-16 py-20 md:py-28">
  <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-2 gap-16 items-center">

    {/* Left: Hero Content */}
    <div>
      <span className="inline-flex items-center gap-2 rounded-full border border-[#E8D7B8] bg-white/70 px-4 py-2 text-sm font-medium text-[#245C43]">
        <span className="h-2 w-2 rounded-full bg-[#F4A340]"></span>
        A smarter way to run your food business
      </span>

      <h1 className="mt-7 text-5xl md:text-6xl font-bold tracking-tight leading-[1.1] text-[#173D30]">
        Your business.
        <br />
        <span className="text-[#D96B32]">Better connected.</span>
      </h1>

      <p className="mt-7 max-w-xl text-lg leading-relaxed text-gray-600">
        Bring your products, inventory, orders and batch records
        together in one simple workspace. Spend less time managing
        operations and more time growing your business.
      </p>

      <div className="mt-9 flex flex-wrap items-center gap-4">
        <Link
          to="/register"
          className="rounded-lg bg-[#173D30] px-7 py-3.5 font-semibold text-white shadow-sm transition hover:bg-[#245C43]"
        >
          Get Started
        </Link>

        <a
          href="#features"
          className="rounded-lg border border-[#245C43]/30 px-7 py-3.5 font-semibold text-[#245C43] transition hover:bg-white"
        >
          Explore Features
        </a>
      </div>

      <p className="mt-6 text-sm text-gray-500">
        Built for food entrepreneurs and growing businesses.
      </p>
    </div>

    {/* Right: Abstract Business Visual */}
    <div className="relative">
      <div className="absolute -inset-5 rounded-[2rem] bg-[#F4A340]/15 blur-2xl"></div>

      <div className="relative rounded-3xl border border-[#E8D7B8] bg-white p-6 md:p-8 shadow-xl shadow-[#173D30]/5">

        <div className="flex items-center justify-between border-b border-gray-100 pb-5">
          <div>
            <p className="text-sm text-gray-500">Your workspace</p>
            <h3 className="mt-1 text-xl font-bold text-[#173D30]">
              Business Overview
            </h3>
          </div>
          <div className="rounded-xl bg-[#FFF8E9] p-3 text-[#245C43]">
            <span className="text-xl">↗</span>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-4 py-6">
          <div className="rounded-2xl bg-[#FFF8E9] p-5">
            <p className="text-sm text-gray-500">Products</p>
            <p className="mt-2 text-3xl font-bold text-[#173D30]">Manage</p>
            <p className="mt-2 text-xs text-[#245C43]">Your product catalogue</p>
          </div>

          <div className="rounded-2xl bg-[#F9EEE2] p-5">
            <p className="text-sm text-gray-500">Inventory</p>
            <p className="mt-2 text-3xl font-bold text-[#173D30]">Track</p>
            <p className="mt-2 text-xs text-[#D96B32]">Your stock and batches</p>
          </div>
        </div>

        <div className="rounded-2xl border border-gray-100 p-5">
          <div className="flex items-center justify-between">
            <p className="font-semibold text-[#173D30]">Order Management</p>
            <span className="rounded-full bg-[#EAF2EC] px-3 py-1 text-xs font-medium text-[#245C43]">
              Organised
            </span>
          </div>

          <div className="mt-5 space-y-3">
            <div className="h-2 w-full rounded-full bg-[#F1EDE5]">
              <div className="h-2 w-3/4 rounded-full bg-[#245C43]"></div>
            </div>
            <div className="flex justify-between text-xs text-gray-500">
              <span>Orders</span>
              <span>One clear workspace</span>
            </div>
          </div>
        </div>

        <div className="mt-5 flex items-center gap-3 rounded-xl bg-[#173D30] p-4 text-white">
          <span className="text-2xl">✓</span>
          <div>
            <p className="text-sm font-semibold">Everything connected</p>
            <p className="mt-1 text-xs text-green-100">
              Products, stock and orders in one place
            </p>
          </div>
        </div>

      </div>
    </div>

  </div>
</section>


     
{/* Features Section */}
<section id="features" className="bg-white px-6 md:px-16 py-24">
  <div className="max-w-7xl mx-auto">

    <div className="max-w-2xl mb-14">
      <p className="text-sm font-bold tracking-widest text-[#D96B32]">
        ONE WORKSPACE. COMPLETE CONTROL.
      </p>

      <h2 className="text-3xl md:text-5xl font-bold tracking-tight text-[#173D30] mt-4">
        Run your operations without the chaos.
      </h2>

      <p className="mt-5 text-lg leading-relaxed text-gray-600">
        From your first product to your latest order, keep the
        essential parts of your business connected and organised.
      </p>
    </div>

    <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">

      {features.map((feature) => (
        <div
          key={feature.number}
          className="group rounded-2xl border border-[#EAE4D8] bg-[#FFFDF8] p-7 md:p-9 transition duration-300 hover:-translate-y-1 hover:border-[#F4A340] hover:shadow-lg hover:shadow-[#173D30]/5"
        >
          <div className="flex items-center justify-between">
            <span className="text-sm font-bold tracking-widest text-[#D96B32]">
              {feature.number}
            </span>

            <span className="text-2xl text-[#245C43] transition group-hover:translate-x-1">
              →
            </span>
          </div>

          <h3 className="mt-8 text-2xl font-bold text-[#173D30]">
            {feature.title}
          </h3>

          <p className="mt-4 max-w-md leading-relaxed text-gray-600">
            {feature.description}
          </p>
        </div>
      ))}

    </div>
  </div>
</section>


     
{/* How It Works */}
<section className="bg-[#FFF8E9] px-6 md:px-16 py-24">
  <div className="max-w-7xl mx-auto">

    <div className="max-w-2xl">
      <p className="text-sm font-bold tracking-widest text-[#D96B32]">
        GET STARTED
      </p>

      <h2 className="mt-4 text-3xl md:text-5xl font-bold tracking-tight text-[#173D30]">
        Simple to start. Easy to manage.
      </h2>

      <p className="mt-5 text-lg leading-relaxed text-gray-600">
        Get your business set up and bring your everyday operations
        into one organised workspace.
      </p>
    </div>

    <div className="mt-14 grid grid-cols-1 md:grid-cols-3 gap-8">

      <div className="border-t-2 border-[#F4A340] pt-7">
        <span className="text-4xl font-bold text-[#D96B32]">01</span>
        <h3 className="mt-6 text-2xl font-bold text-[#173D30]">
          Set up
        </h3>
        <p className="mt-4 leading-relaxed text-gray-600">
          Create your seller account and add your business details
          to get started.
        </p>
      </div>

      <div className="border-t-2 border-[#F4A340] pt-7">
        <span className="text-4xl font-bold text-[#D96B32]">02</span>
        <h3 className="mt-6 text-2xl font-bold text-[#173D30]">
          Organise
        </h3>
        <p className="mt-4 leading-relaxed text-gray-600">
          Add your products, record stock batches and manage
          incoming orders.
        </p>
      </div>

      <div className="border-t-2 border-[#F4A340] pt-7">
        <span className="text-4xl font-bold text-[#D96B30]">03</span>
        <h3 className="mt-6 text-2xl font-bold text-[#173D30]">
          Stay in control
        </h3>
        <p className="mt-4 leading-relaxed text-gray-600">
          Keep track of your operations and make batch information
          accessible through batch lookup.
        </p>
      </div>

    </div>

    <Link
      to="/register"
      className="inline-flex mt-14 rounded-lg bg-[#173D30] px-7 py-3.5 font-semibold text-white transition hover:bg-[#245C43]"
    >
      Create Your Account →
    </Link>

  </div>
</section>


{/* Footer */}
<footer className="bg-[#173D30] px-6 md:px-16 py-10">
  <div className="max-w-7xl mx-auto">

    <div className="flex flex-col md:flex-row justify-between gap-8 pb-8">

      <div>
        <Link to="/" className="text-2xl font-bold text-white">
          Ruchi<span className="text-[#F4A340]">-Setu</span>
        </Link>

        <p className="mt-3 max-w-sm text-sm leading-relaxed text-green-100/80">
          A simpler way for food businesses to manage products,
          inventory, orders and batch traceability.
        </p>
      </div>

      <div>
        <p className="font-semibold text-white mb-4">Get started</p>

        <div className="flex flex-col gap-3 text-sm text-green-100/80">
          <Link to="/register" className="hover:text-[#F4A340] transition">
            Create an account
          </Link>
          <Link to="/login" className="hover:text-[#F4A340] transition">
            Seller login
          </Link>
        </div>
      </div>

    </div>

    <div className="border-t border-white/15 pt-6 flex flex-col sm:flex-row justify-between gap-3">
      <p className="text-xs text-green-100/70">
        © {new Date().getFullYear()} Ruchi-Setu. All rights reserved.
      </p>

      <p className="text-xs text-green-100/70">
        Built for food entrepreneurs.
      </p>
    </div>

  </div>
</footer>

    </div>
  );
}

export default HomePage;
