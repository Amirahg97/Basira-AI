import { BRAND_NAME, BRAND_TAGLINE } from "../branding";
import BrandMark from "./BrandMark";
import "./BrandIdentity.css";

function BrandIdentity({ compact = false }) {
  return (
    <div className={compact ? "basira-brand basira-brand--compact" : "basira-brand"}>
      <BrandMark className="basira-brand__mark" size={compact ? 168 : 194} />

      <h1 className="basira-brand__name">{BRAND_NAME}</h1>

      <p className="basira-brand__tagline">{BRAND_TAGLINE}</p>
    </div>
  );
}

export default BrandIdentity;
