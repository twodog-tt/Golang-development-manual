package cn.wenyi.knowledge.payment;

/** Canonical positive atomic units. Never accepts a JSON floating-point/number token. */
public record AtomicAmount(long value) {
    public AtomicAmount {
        if (value < 1 || value > 1_000_000_000_000_000_000L) {
            throw new LabException(422, "invalid_amount");
        }
    }

    public static AtomicAmount parse(Object raw) {
        if (!(raw instanceof String text) || !text.matches("[1-9][0-9]{0,18}")) {
            throw new LabException(422, "invalid_amount");
        }
        try {
            return new AtomicAmount(Long.parseLong(text));
        } catch (NumberFormatException error) {
            throw new LabException(422, "invalid_amount");
        }
    }
}
