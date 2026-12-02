
import { Link } from 'react-router-dom';

function OrdersPage() {
  const orders = [
    {
      id: 'RS1024',
      customer: 'Ananya Sharma',
      phone: '9876543210',
      items: 'Mango Pickle × 2, Lemon Pickle × 1',
      date: '04 Dec 2026',
      amount: 450,
      status: 'Pending',
    },
    {
      id: 'RS1023',
      customer: 'Rahul Mehta',
      phone: '9876543211',
      items: 'Lemon Pickle × 2',
      date: '03 Dec 2026',
      amount: 320,
      status: 'Confirmed',
    },
    {
      id: 'RS1022',
      customer: 'Priya Nair',
      phone: '9876543212',
      items: 'Mixed Vegetable Pickle × 1',
      date: '02 Dec 2026',
      amount: 180,
      status: 'Delivered',
    },
    {
      id: 'RS1021',
      customer: 'Arjun Rao',
      phone: '9876543213',
      items: 'Garlic Pickle × 2',
      date: '01 Dec 2026',
      amount: 240,
      status: 'Cancelled',
    },
  ];

  const statusStyle = {
    Pending: 'bg-orange-100 text-orange-700',
    Confirmed: 'bg-blue-100 text-blue-700',
    Delivered: 'bg-green-100 text-green-700',
    Cancelled: 'bg-red-100 text-red-700',
  };

  return (
    <div className="min-h-screen bg-[#FFF8E9] p-5 md:p-10">
      <div className="mx-auto max-w-6xl">

        <Link
          to="/seller"
          className="text-sm font-medium text-[#245C43] hover:underline"
        >
          ← Back to Dashboard
        </Link>

        {/* Header */}
        <div className="mt-6">
          <p className="text-sm font-semibold text-[#D96B32]">
            SELLER WORKSPACE
          </p>

          <h1 className="mt-2 text-3xl font-bold text-[#173D30]">
            Orders
          </h1>

          <p className="mt-2 text-sm text-gray-600">
            View and manage your customer orders.
          </p>
        </div>

        {/* Summary Cards */}
        <div className="mt-8 grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5">
            <p className="text-sm text-gray-500">Total Orders</p>
            <h2 className="mt-2 text-3xl font-bold text-[#173D30]">
              4
            </h2>
          </div>

          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5">
            <p className="text-sm text-gray-500">Pending Orders</p>
            <h2 className="mt-2 text-3xl font-bold text-[#D96B32]">
              1
            </h2>
          </div>

          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5">
            <p className="text-sm text-gray-500">Delivered Orders</p>
            <h2 className="mt-2 text-3xl font-bold text-green-700">
              1
            </h2>
          </div>
        </div>

        {/* Orders Table */}
        <section className="mt-8 rounded-xl border border-[#EAE4D8] bg-white p-5 shadow-sm">

          <h2 className="text-lg font-bold text-[#173D30]">
            All Orders
          </h2>

          <div className="mt-5 overflow-x-auto">
            <table className="w-full min-w-[850px] text-left text-sm">

              <thead>
                <tr className="border-b border-[#EAE4D8] text-gray-500">
                  <th className="pb-3 font-medium">Order ID</th>
                  <th className="pb-3 font-medium">Customer</th>
                  <th className="pb-3 font-medium">Items</th>
                  <th className="pb-3 font-medium">Delivery Date</th>
                  <th className="pb-3 font-medium">Amount</th>
                  <th className="pb-3 font-medium">Status</th>
                </tr>
              </thead>

              <tbody>
                {orders.map((order) => (
                  <tr
                    key={order.id}
                    className="border-b border-[#F1ECE3] last:border-0"
                  >
                    <td className="py-4 font-semibold text-[#245C43]">
                      #{order.id}
                    </td>

                    <td className="py-4">
                      <p className="font-medium text-[#173D30]">
                        {order.customer}
                      </p>
                      <p className="mt-1 text-xs text-gray-500">
                        {order.phone}
                      </p>
                    </td>

                    <td className="max-w-48 py-4 text-gray-600">
                      {order.items}
                    </td>

                    <td className="py-4 text-gray-600">
                      {order.date}
                    </td>

                    <td className="py-4 font-semibold text-[#173D30]">
                      ₹{order.amount}
                    </td>

                    <td className="py-4">
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-semibold ${statusStyle[order.status]}`}
                      >
                        {order.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>

            </table>
          </div>
        </section>

      </div>
    </div>
  );
}

export default OrdersPage;
