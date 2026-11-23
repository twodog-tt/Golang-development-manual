package cn.wenyi.knowledge.payment;

import com.zaxxer.hikari.HikariConfig;
import com.zaxxer.hikari.HikariDataSource;
import javax.sql.DataSource;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.env.Environment;

@Configuration
class DatabaseConfiguration {
    @Bean
    DataSource dataSource(Environment env) {
        String url = env.getRequiredProperty("lab.jdbc-url");
        if (!url.matches("jdbc:postgresql://(?:127\\.0\\.0\\.1|localhost):[0-9]+/java_lab_[a-z0-9_]+(?:\\?.*)?")) {
            throw new IllegalArgumentException("This lab requires a loopback PostgreSQL database named java_lab_*");
        }
        HikariConfig config = new HikariConfig();
        config.setJdbcUrl(url);
        config.setUsername(env.getRequiredProperty("lab.db-user"));
        config.setPassword(env.getRequiredProperty("lab.db-password"));
        config.setMaximumPoolSize(8);
        config.setMinimumIdle(1);
        config.setConnectionTimeout(1000);
        config.setPoolName("java-payment-lab");
        config.addDataSourceProperty("connectTimeout", "2");
        config.addDataSourceProperty("socketTimeout", "5");
        config.addDataSourceProperty("options", "-c statement_timeout=3000 -c lock_timeout=1500");
        return new HikariDataSource(config);
    }
}
