import { Link } from "react-router-dom";
import murdleLogo from "../assets/murdle-logo.png";

export default function Layout({ children }) {
    return (
        <>
            <div className="logo-container">
                <Link to="/" aria-label="Back to the list of cases">
                    <img src={murdleLogo} alt="Murdle" className="logo" />
                </Link>
            </div>

            {children}
        </>
    );
}
