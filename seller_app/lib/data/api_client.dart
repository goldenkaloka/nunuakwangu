import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

const _sessionKey = 'seller_api_token';

Future<String?> readSessionToken() async =>
    (await SharedPreferences.getInstance()).getString(_sessionKey);

Future<void> saveSessionToken(String token) async =>
    (await SharedPreferences.getInstance()).setString(_sessionKey, token);

Future<void> clearSessionToken() async =>
    (await SharedPreferences.getInstance()).remove(_sessionKey);

class ApiException implements Exception {
  ApiException(this.message, this.status, {this.code});

  final String message;
  final int status;
  final String? code;

  bool get isUnauthorized => status == 401;

  @override
  String toString() => message;
}

String resolveApiBaseUrl() {
  const env = String.fromEnvironment('API_BASE_URL');
  if (env.isNotEmpty) return env;
  return 'https://nunuakwangu.mwanachuoshop.com';
}

class ApiClient {
  ApiClient({String? baseUrl, this.token})
    : baseUrl = baseUrl ?? resolveApiBaseUrl();

  final String baseUrl;
  String? token;
  final http.Client _http = http.Client();

  Future<Map<String, dynamic>> get(String path) => _send('GET', path);

  Future<Map<String, dynamic>> post(
    String path, [
    Map<String, dynamic>? body,
  ]) => _send('POST', path, body: body);

  Future<Map<String, dynamic>> postMultipart(
    String path, {
    Map<String, String> fields = const {},
    List<UploadFile> files = const [],
  }) async {
    final uri = Uri.parse('$baseUrl$path');
    final request = http.MultipartRequest('POST', uri)
      ..headers['Accept'] = 'application/json'
      ..fields.addAll(fields);
    if (token != null) request.headers['Authorization'] = 'Bearer $token';
    for (final file in files) {
      request.files.add(
        http.MultipartFile.fromBytes(
          file.field,
          file.bytes,
          filename: file.filename,
        ),
      );
    }
    http.Response response;
    try {
      final streamed = await _http
          .send(request)
          .timeout(const Duration(seconds: 45));
      response = await http.Response.fromStream(streamed);
    } on TimeoutException {
      throw ApiException('Picha inatumwa taratibu. Jaribu tena.', 0);
    } catch (_) {
      throw ApiException(
        'Imeshindikana kufikia server. Angalia mtandao au API_BASE_URL.',
        0,
      );
    }
    return _handle(response);
  }

  Future<Map<String, dynamic>> _send(
    String method,
    String path, {
    Map<String, dynamic>? body,
  }) async {
    final uri = Uri.parse('$baseUrl$path');
    final headers = <String, String>{
      'Content-Type': 'application/json',
      if (token != null) 'Authorization': 'Bearer $token',
    };
    http.Response response;
    try {
      final request = switch (method) {
        'POST' => _http.post(
          uri,
          headers: headers,
          body: jsonEncode(body ?? {}),
        ),
        _ => _http.get(uri, headers: headers),
      };
      response = await request.timeout(const Duration(seconds: 20));
    } on TimeoutException {
      throw ApiException('Mtandao ni wa polepole. Jaribu tena.', 0);
    } catch (_) {
      throw ApiException(
        'Imeshindikana kufikia server. Angalia mtandao au API_BASE_URL.',
        0,
      );
    }

    Map<String, dynamic> data = {};
    try {
      final decoded = jsonDecode(response.body);
      if (decoded is Map<String, dynamic>) data = decoded;
    } catch (_) {}

    if (response.statusCode >= 200 && response.statusCode < 300) {
      return data;
    }
    throw ApiException(
      (data['error'] ?? 'Hitilafu imetokea (${response.statusCode}).')
          .toString(),
      response.statusCode,
      code: data['code']?.toString(),
    );
  }

  Map<String, dynamic> _handle(http.Response response) {
    Map<String, dynamic> data = {};
    try {
      final decoded = jsonDecode(response.body);
      if (decoded is Map<String, dynamic>) data = decoded;
    } catch (_) {}

    if (response.statusCode >= 200 && response.statusCode < 300) {
      return data;
    }
    throw ApiException(
      (data['error'] ?? 'Hitilafu imetokea (${response.statusCode}).')
          .toString(),
      response.statusCode,
      code: data['code']?.toString(),
    );
  }
}

class UploadFile {
  const UploadFile({
    required this.field,
    required this.filename,
    required this.bytes,
  });

  final String field;
  final String filename;
  final List<int> bytes;
}

class LoginResult {
  const LoginResult({required this.token, required this.firstName});

  final String token;
  final String firstName;
}

Future<LoginResult> loginSeller({
  required String phone,
  required String password,
  String? baseUrl,
}) async {
  final api = ApiClient(baseUrl: baseUrl);
  final data = await api.post('/api/seller/v1/login/', {
    'phone': phone,
    'password': password,
  });
  return LoginResult(
    token: data['token'] as String,
    firstName:
        (data['seller'] as Map<String, dynamic>)['first_name'] as String? ?? '',
  );
}
