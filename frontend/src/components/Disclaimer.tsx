import { motion } from "framer-motion";

export default function Disclaimer() {
  return (
    <motion.p className="disclaimer"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ delay: 1.2, duration: 0.5 }}>
      MindAnchor is not a substitute for professional mental health care. In crisis, call iCall{" "}
      <strong>9152987821</strong> or Kiran <strong>1800-599-0019</strong>.
    </motion.p>
  );
}
