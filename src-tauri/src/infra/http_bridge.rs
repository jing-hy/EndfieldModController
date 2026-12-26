// SPDX-License-Identifier: AGPL-3.0-only
//! 本地回环 HTTP 桥接客户端：隔离普通长超时（120s）与监督轮询短超时（5s）。

use serde_json::{json, Value};
use std::time::Duration;

pub struct HttpBridgeClient {
    http: ureq::Agent,
    http_fast: ureq::Agent,
}

impl HttpBridgeClient {
    pub fn new() -> Self {
        let http = ureq::AgentBuilder::new()
            .timeout_connect(Duration::from_secs(3))
            .timeout_read(Duration::from_secs(120))
            .build();
        let http_fast = ureq::AgentBuilder::new()
            .timeout_connect(Duration::from_secs(1))
            .timeout_read(Duration::from_secs(5))
            .build();
        Self { http, http_fast }
    }

    pub fn health_check(&self, port: u16) -> Result<(), String> {
        let health_url = format!("http://127.0.0.1:{port}/health");
        self.http_fast
            .get(&health_url)
            .call()
            .map(|_| ())
            .map_err(|e| format!("后台健康检查失败: {e}"))
    }

    pub fn invoke(
        &self,
        port: u16,
        token: &str,
        method: &str,
        args: Vec<Value>,
        fast: bool,
    ) -> Result<Value, String> {
        let agent = if fast { &self.http_fast } else { &self.http };
        let url = format!("http://127.0.0.1:{port}/invoke");
        let resp = agent
            .post(&url)
            .set("Authorization", &format!("Bearer {token}"))
            .send_json(json!({ "method": method, "args": args }));

        match resp {
            Ok(ok_resp) => {
                let body: Value = ok_resp
                    .into_json()
                    .map_err(|e| format!("解析后台返回失败: {e}"))?;
                if body.get("ok").and_then(Value::as_bool) == Some(true) {
                    Ok(body.get("result").cloned().unwrap_or(Value::Null))
                } else {
                    Err(body
                        .get("error")
                        .and_then(Value::as_str)
                        .unwrap_or("后台调用失败")
                        .to_string())
                }
            }
            Err(ureq::Error::Status(_, err_resp)) => {
                let body: Value = err_resp.into_json().unwrap_or(Value::Null);
                Err(body
                    .get("error")
                    .and_then(Value::as_str)
                    .unwrap_or("后台返回错误")
                    .to_string())
            }
            Err(err) => Err(format!("通信失败: {err}")),
        }
    }

    pub fn shutdown(&self, port: u16, token: &str) {
        let url = format!("http://127.0.0.1:{port}/shutdown");
        let _ = self
            .http_fast
            .post(&url)
            .set("Authorization", &format!("Bearer {token}"))
            .timeout(Duration::from_millis(800))
            .call();
    }
}
