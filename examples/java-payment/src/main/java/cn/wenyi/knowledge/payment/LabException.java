package cn.wenyi.knowledge.payment;

public class LabException extends RuntimeException {
    private final int status;

    public LabException(int status, String code) {
        super(code);
        this.status = status;
    }

    public int status() { return status; }
}
