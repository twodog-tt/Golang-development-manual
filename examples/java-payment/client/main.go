// The Go caller shares the Java service's string amount and idempotency contract.
package main

import (
	"bytes"
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"regexp"
	"time"
)

func main() {
	if err := execute(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

func execute() error {
	base := flag.String("base-url", "http://127.0.0.1:8080", "loopback lab service")
	key := flag.String("key", "", "stable business intent key")
	amount := flag.String("amount", "", "positive atomic units as a string")
	query := flag.Bool("query", false, "query the same business intent after an unknown result")
	flag.Parse()
	u, err := url.Parse(*base)
	if err != nil || u.Scheme != "http" || u.Hostname() != "127.0.0.1" || u.User != nil {
		return fmt.Errorf("base-url must point to the HTTP loopback lab")
	}
	if !regexp.MustCompile(`^[A-Za-z0-9_-]{1,64}$`).MatchString(*key) || len(os.Getenv("PAYMENT_TOKEN")) < 16 {
		return fmt.Errorf("set key and PAYMENT_TOKEN")
	}
	method, path := http.MethodGet, "/payments/by-key?key="+url.QueryEscape(*key)
	var body io.Reader
	if !*query {
		if !regexp.MustCompile(`^[1-9][0-9]{0,18}$`).MatchString(*amount) {
			return fmt.Errorf("amount must be canonical positive atomic units; server enforces the range")
		}
		payload, _ := json.Marshal(map[string]string{"idempotencyKey": *key, "amount": *amount})
		method, path, body = http.MethodPost, "/payments", bytes.NewReader(payload)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()
	req, err := http.NewRequestWithContext(ctx, method, *base+path, body)
	if err != nil {
		return err
	}
	req.Header.Set("Authorization", "Bearer "+os.Getenv("PAYMENT_TOKEN"))
	req.Header.Set("Content-Type", "application/json")
	response, err := http.DefaultClient.Do(req)
	if err != nil {
		return fmt.Errorf("unknown remote result; query the same key before deciding to retry: %w", err)
	}
	defer response.Body.Close()
	data, err := io.ReadAll(io.LimitReader(response.Body, 65537))
	if err != nil || len(data) > 65536 {
		return fmt.Errorf("invalid/unknown response; query the same key")
	}
	if response.StatusCode != http.StatusOK {
		return fmt.Errorf("HTTP %d: %s", response.StatusCode, data)
	}
	var payment struct {
		ID     string `json:"id"`
		Amount string `json:"amount"`
		Key    string `json:"idempotencyKey"`
	}
	if err := json.Unmarshal(data, &payment); err != nil || payment.ID == "" || payment.Amount == "" || payment.Key != *key {
		return fmt.Errorf("response contract mismatch")
	}
	fmt.Println(string(data))
	return nil
}
