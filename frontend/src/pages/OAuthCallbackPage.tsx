import { useEffect } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../stores/authStore";

export default function OAuthCallbackPage() {
  const [params] = useSearchParams();
  const { setToken } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    const token = params.get("token");
    if (token) {
      setToken(token);
      navigate("/sessions", { replace: true });
    }
  }, [params, setToken, navigate]);

  return <div className="container">Signing you in…</div>;
}
