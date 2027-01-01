import { NavLink } from "react-router-dom";

const navigationItems = [
  {
    path: "/",
    icon: "◈",
    label: "AI Ops Dashboard",
    end: true,
  },
  {
    path: "/erp-retail-analytics",
    icon: "▦",
    label: "ERP Analytics",
    end: false,
  },
];

export default function Navigation() {
  return (
    <nav
      className="dashboard-navigation"
      aria-label="Main navigation"
    >
      {navigationItems.map((item) => (
        <NavLink
          key={item.path}
          to={item.path}
          end={item.end}
          className={({ isActive }) =>
            `dashboard-navigation__link ${
              isActive ? "dashboard-navigation__link--active" : ""
            }`
          }
        >
          <span
            className="dashboard-navigation__icon"
            aria-hidden="true"
          >
            {item.icon}
          </span>

          <span>{item.label}</span>
        </NavLink>
      ))}
    </nav>
  );
}